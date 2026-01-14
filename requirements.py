def count_words(text):
    """
    Count word occurrences in text, excluding common connective words.
    
    Args:
        text: String of text to analyze
        
    Returns:
        Dictionary with word counts
    """
    # Common stop words to exclude (reduced list to preserve more meaning)
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been',
        'it', 'its', 'this', 'that'
    }
    
    # Convert to lowercase and split into words
    words = text.lower().split()
    
    # Count words, excluding stop words and non-alphabetic tokens
    word_count = {}
    for word in words:
        # Remove punctuation
        word = ''.join(c for c in word if c.isalpha())
        
        # Skip if empty, in stop words, or too short
        if word and word not in stop_words and len(word) > 1:
            word_count[word] = word_count.get(word, 0) + 1
    
    return word_count


def process_requirements_csv():
    """
    Read reqs.csv from the same folder and run count_words on each string in column B and D.
    
    Returns:
        Tuple of (old_requirements, new_requirements, text_mapping_b, text_mapping_d), where:
        - old_requirements: List of tuples (col_a_value, word_counts_dict) for column B
        - new_requirements: List of tuples (col_c_value, word_counts_dict) for column D
        - text_mapping_b: Dictionary mapping {col_a: text_b}
        - text_mapping_d: Dictionary mapping {col_c: text_d}
    """
    import csv
    import os
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, 'reqs.csv')
    
    old_requirements = []
    new_requirements = []
    text_mapping_b = {}
    text_mapping_d = {}
    
    # Try different encodings in order of likelihood
    encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252', 'iso-8859-1']
    
    csvfile = None
    for encoding in encodings:
        try:
            csvfile = open(csv_path, 'r', encoding=encoding)
            reader = csv.reader(csvfile)
            # Skip header row if present
            next(reader, None)
            
            for row in reader:
                if len(row) > 3:  # Ensure all columns exist
                    col_a = row[0]
                    text_b = row[1]
                    col_c = row[2]
                    text_d = row[3]
                    
                    word_counts_b = count_words(text_b)
                    word_counts_d = count_words(text_d)
                    
                    old_requirements.append((col_a, word_counts_b))
                    new_requirements.append((col_c, word_counts_d))
                    text_mapping_b[col_a] = text_b
                    text_mapping_d[col_c] = text_d
            
            csvfile.close()
            print(f"Successfully read CSV with {encoding} encoding")
            break
            
        except UnicodeDecodeError:
            if csvfile:
                csvfile.close()
            if encoding == encodings[-1]:
                raise ValueError(f"Could not decode CSV file with any of the attempted encodings: {encodings}")
            continue
        except Exception as e:
            if csvfile:
                csvfile.close()
            raise e
    
    return old_requirements, new_requirements, text_mapping_b, text_mapping_d


def calculate_similarity(word_count1, word_count2):
    """
    Calculate similarity score between two word count dictionaries using cosine similarity.
    
    Args:
        word_count1: Dictionary of word counts from first text
        word_count2: Dictionary of word counts from second text
        
    Returns:
        Float between 0 and 1, where 1 means identical and 0 means no common words
    """
    import math
    
    # Handle empty dictionaries
    if not word_count1 or not word_count2:
        return 0.0
    
    # If both texts have very few words (less than 2), penalize the similarity
    if len(word_count1) < 2 and len(word_count2) < 2:
        # Only give high score if they have the exact same single word
        if word_count1 == word_count2:
            return 0.5  # Maximum 0.5 for single-word matches
        else:
            return 0.0
    
    # Get all unique words from both dictionaries
    all_words = set(word_count1.keys()) | set(word_count2.keys())
    
    # Calculate dot product and magnitudes
    dot_product = 0
    magnitude1 = 0
    magnitude2 = 0
    
    for word in all_words:
        count1 = word_count1.get(word, 0)
        count2 = word_count2.get(word, 0)
        
        dot_product += count1 * count2
        magnitude1 += count1 ** 2
        magnitude2 += count2 ** 2
    
    # Calculate cosine similarity
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
    
    similarity = dot_product / (math.sqrt(magnitude1) * math.sqrt(magnitude2))
    
    return similarity


def export_similarity_matrix(similarity_results, output_filename='similarity_matrix.csv'):
    """
    Export similarity results to a CSV matrix format.
    
    Args:
        similarity_results: List of tuples (col_a_value, col_c_value, similarity_score)
        output_filename: Name of the output CSV file
    """
    import csv
    import os
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(script_dir, output_filename)
    
    # Extract unique values for rows (column A) and columns (column C)
    col_a_values = []
    col_c_values = []
    
    # Build a dictionary for quick lookup: (col_a, col_c) -> score
    score_dict = {}
    
    for col_a, col_c, score in similarity_results:
        if col_a not in col_a_values:
            col_a_values.append(col_a)
        if col_c not in col_c_values:
            col_c_values.append(col_c)
        score_dict[(col_a, col_c)] = score
    
    # Write to CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        
        # Write header row (first cell empty, then all column C values)
        header = [''] + col_c_values
        writer.writerow(header)
        
        # Write data rows
        for col_a in col_a_values:
            row = [col_a]
            for col_c in col_c_values:
                score = score_dict.get((col_a, col_c), 0.0)
                row.append(f'{score:.4f}')
            writer.writerow(row)
    
    print(f"Similarity matrix exported to {output_path}")


def export_best_matches(similarity_results, text_mapping_b, text_mapping_d, output_filename='matches.csv', debug=False):
    """
    Export best matches for each column B item to CSV.
    
    Args:
        similarity_results: List of tuples (col_a_value, col_c_value, similarity_score)
        text_mapping_b: Dictionary mapping column A IDs to column B text
        text_mapping_d: Dictionary mapping column C IDs to column D text
        output_filename: Name of the output CSV file
        debug: If True, add debug columns showing word counts
    """
    import csv
    import os
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(script_dir, output_filename)
    
    # Build a dictionary: col_a -> list of (col_c, score) tuples
    matches_dict = {}
    
    for col_a, col_c, score in similarity_results:
        if col_a not in matches_dict:
            matches_dict[col_a] = []
        matches_dict[col_a].append((col_c, score))
    
    # Find top 3 matches for each col_a
    best_matches = []
    for col_a, matches in matches_dict.items():
        # Sort by score (descending) and get top 3 matches
        sorted_matches = sorted(matches, key=lambda x: x[1], reverse=True)
        best_match = sorted_matches[0] if len(sorted_matches) > 0 else (None, 0.0)
        second_match = sorted_matches[1] if len(sorted_matches) > 1 else (None, 0.0)
        third_match = sorted_matches[2] if len(sorted_matches) > 2 else (None, 0.0)
        best_matches.append((col_a, best_match, second_match, third_match))
    
    # Sort by best match similarity score (descending) for easier review
    best_matches.sort(key=lambda x: x[1][1], reverse=True)
    
    # Write to CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        
        # Write header
        if debug:
            writer.writerow(['Column A (Old ID)', 'Column B (Old Text)', 
                           'Column C (New ID)', 'Column D (New Text)', 'Similarity Score', 
                           'Texts Match?', 'B Word Count', 'D Word Count',
                           '2nd Best Match ID', '2nd Best Match Text', '2nd Best Match Score',
                           '3rd Best Match ID', '3rd Best Match Text', '3rd Best Match Score'])
        else:
            writer.writerow(['Column A (Old ID)', 'Column B (Old Text)', 
                           'Column C (New ID)', 'Column D (New Text)', 'Similarity Score',
                           '2nd Best Match ID', '2nd Best Match Text', '2nd Best Match Score',
                           '3rd Best Match ID', '3rd Best Match Text', '3rd Best Match Score'])
        
        # Write best matches
        for col_a, best_match, second_match, third_match in best_matches:
            col_c, score = best_match
            text_b = text_mapping_b.get(col_a, '')
            text_d = text_mapping_d.get(col_c, '') if col_c else ''
            
            # Only include 2nd and 3rd matches if similarity score is below 1.0
            if score < 1.0:
                second_id, second_score = second_match
                second_text = text_mapping_d.get(second_id, '') if second_id else ''
                third_id, third_score = third_match
                third_text = text_mapping_d.get(third_id, '') if third_id else ''
            else:
                second_id = second_text = third_id = third_text = ''
                second_score = third_score = ''
            
            if debug:
                # Check if texts are identical (after normalizing whitespace)
                texts_match = text_b.strip().lower() == text_d.strip().lower() if text_d else False
                word_count_b = count_words(text_b)
                word_count_d = count_words(text_d) if text_d else {}
                writer.writerow([col_a, text_b, col_c or '', text_d, f'{score:.4f}', 
                               'YES' if texts_match else 'NO',
                               len(word_count_b), len(word_count_d),
                               second_id or '', second_text, f'{second_score:.4f}' if second_score else '',
                               third_id or '', third_text, f'{third_score:.4f}' if third_score else ''])
            else:
                writer.writerow([col_a, text_b, col_c or '', text_d, f'{score:.4f}',
                               second_id or '', second_text, f'{second_score:.4f}' if second_score else '',
                               third_id or '', third_text, f'{third_score:.4f}' if third_score else ''])
    
    print(f"Best matches exported to {output_path}")


def compute_similarity_batch(args):
    """
    Helper function for parallel processing of similarity calculations.
    """
    col_a_val, word_counts_b, new_requirements = args
    results = []
    for col_c_val, word_counts_d in new_requirements:
        similarity_score = calculate_similarity(word_counts_b, word_counts_d)
        results.append((col_a_val, col_c_val, similarity_score))
    return results


def main(use_multiprocessing=False, num_workers=None):
    """
    Main function to process requirements CSV and generate similarity matrix.
    
    Args:
        use_multiprocessing: If True, use parallel processing for similarity calculations
        num_workers: Number of worker processes (default: CPU count)
    """
    import math
    import time
    
    start_time = time.time()
    
    # Step 1: Read the CSV using process_requirements_csv
    print("Reading CSV file...")
    old_requirements, new_requirements, text_mapping_b, text_mapping_d = process_requirements_csv()
    
    print(f"Loaded {len(old_requirements)} old requirements and {len(new_requirements)} new requirements")
    
    # Step 2 & 3: Compare each B to each D and store results
    total_comparisons = len(old_requirements) * len(new_requirements)
    print(f"Calculating {total_comparisons:,} similarity scores...")
    
    similarity_results = []
    
    if use_multiprocessing and total_comparisons > 100:
        from multiprocessing import Pool, cpu_count
        
        num_workers = num_workers or cpu_count()
        print(f"Using {num_workers} worker processes")
        
        # Prepare batches for parallel processing
        tasks = [(col_a_val, word_counts_b, new_requirements)
                 for col_a_val, word_counts_b in old_requirements]
        
        with Pool(num_workers) as pool:
            batch_results = pool.map(compute_similarity_batch, tasks)
            for batch in batch_results:
                similarity_results.extend(batch)
    else:
        # Sequential processing with progress indicator
        for i, (col_a_val, word_counts_b) in enumerate(old_requirements):
            for col_c_val, word_counts_d in new_requirements:
                similarity_score = calculate_similarity(word_counts_b, word_counts_d)
                similarity_results.append((col_a_val, col_c_val, similarity_score))
            
            # Progress indicator every 10% or 10 items
            if (i + 1) % max(1, len(old_requirements) // 10) == 0 or i == len(old_requirements) - 1:
                progress = (i + 1) / len(old_requirements) * 100
                print(f"Progress: {progress:.1f}% ({i + 1}/{len(old_requirements)} rows)")
    
    # Step 4: Export to CSV matrix
    print("\nExporting similarity matrix...")
    export_similarity_matrix(similarity_results)
    
    # Step 5: Export best matches with debug info
    print("Exporting best matches with debug information...")
    export_best_matches(similarity_results, text_mapping_b, text_mapping_d, debug=False)
    
    elapsed_time = time.time() - start_time
    print(f"\nTotal processing time: {elapsed_time:.2f} seconds")
    print(f"Average time per comparison: {elapsed_time/total_comparisons*1000:.3f} ms")


# Example usage:
# text = "The quick brown fox jumps over the lazy dog. The fox was very quick."
# result = count_words(text)
# print(result)
# Output: {'quick': 2, 'brown': 1, 'fox': 2, 'jumps': 1, 'over': 1, 'lazy': 1, 'dog': 1, 'very': 1}

# To process CSV:
# old_requirements, new_requirements = process_requirements_csv()
# print("Old requirements:", old_requirements)
# print("New requirements:", new_requirements)

# To compare two texts:
# text1 = "The quick brown fox jumps over the lazy dog"
# text2 = "A fast brown fox leaps over a sleepy dog"
# counts1 = count_words(text1)
# counts2 = count_words(text2)
# similarity = calculate_similarity(counts1, counts2)
# print(f"Similarity score: {similarity:.2f}")  # Higher score means more similar

# To run the main function:
# For small datasets (sequential processing):
#if __name__ == "__main__":
#    main()

# For large datasets (parallel processing):
if __name__ == "__main__":
    main(use_multiprocessing=True, num_workers=4)