"""
Script to search for papers from CSV file using Semantic Scholar API.
Reads paper titles from a CSV file and searches for papers in a specified range.
Usage: python search_csv_papers.py [start_index] [end_index]
       Indices are 1-based. If not specified, defaults to papers 4 through end.
"""
import csv
import sys
import yaml
import time
from pathlib import Path

# Add scripts directory to path to import s2_query
sys.path.insert(0, str(Path(__file__).parent))
from s2_query import search_paper_by_title, fetch_paper_references, get_paper_by_id


def main():
    # Parse command line arguments for range
    start_idx = 4  # Default: start from paper 4 (1-based index)
    end_idx = None  # Default: process until end

    if len(sys.argv) > 1:
        start_idx = int(sys.argv[1])
    if len(sys.argv) > 2:
        end_idx = int(sys.argv[2])
    # Path to CSV file
    csv_path = Path(__file__).parent.parent / "data" / "lierature_review_iclr(Sheet1).csv"

    if not csv_path.exists():
        print(f"Error: CSV file not found at {csv_path}")
        return

    print(f"Reading papers from: {csv_path}\n")

    # Read CSV and get titles in specified range
    # Try different encodings to handle various file formats
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    all_titles = []

    for encoding in encodings:
        try:
            with open(csv_path, 'r', encoding=encoding) as f:
                reader = csv.DictReader(f)
                all_titles = [row['Title'] for row in reader]
            print(f"Successfully read file with {encoding} encoding")
            break
        except (UnicodeDecodeError, KeyError):
            continue

    if not all_titles:
        print("Error: Could not read CSV file with any supported encoding")
        return

    # Apply range selection (convert to 0-based indexing)
    if end_idx is None:
        end_idx = len(all_titles)

    titles = all_titles[start_idx - 1:end_idx]

    print(f"Total papers in CSV: {len(all_titles)}")
    print(f"Processing papers {start_idx} to {min(end_idx, len(all_titles))} ({len(titles)} papers)\n")
    print("=" * 80)

    # Prepare output file name
    output_path = Path(__file__).parent.parent / "data" / f"search_results_{start_idx}-{min(end_idx, len(all_titles))}.yaml"

    # Structure to hold all papers
    iclr_2026_papers = []

    # Search for each ICLR 2026 title
    for i, title in enumerate(titles, 1):
        actual_paper_num = start_idx + i - 1
        print(f"\n[{actual_paper_num}/{len(all_titles)}] Searching for: {title}")
        print("-" * 80)

        try:
            result = search_paper_by_title(title)

            # Add delay after API call
            time.sleep(3)
        except Exception as e:
            print(f"   Error searching for paper: {e}")
            result = None

        if result:
            print(f"   Found:")
            print(f"   Title: {result.get('title')}")
            print(f"   Paper ID: {result.get('paperId')}")
            print(f"   Year: {result.get('year')}")
            abstract = result.get('abstract', 'N/A')
            if abstract and abstract != 'N/A':
                print(f"   Abstract: {abstract[:150]}...")
            else:
                print(f"   Abstract: N/A")

            # Fetch references
            print(f"\n   Fetching references...")
            try:
                references = fetch_paper_references(result.get('paperId'))
                if references is None:
                    references = []
                print(f"   Found {len(references)} references")
            except Exception as e:
                print(f"   Error fetching references: {e}")
                references = []

            # Add delay after API call
            time.sleep(3)

            # Store ICLR 2026 paper data with references grouped under it
            iclr_paper_data = {
                'paper_type': 'ICLR_2026',
                'title': result.get('title'),
                'paperId': result.get('paperId'),
                'year': result.get('year'),
                'abstract': result.get('abstract'),
                'reference_count': len(references),
                'references': []
            }

            # Fetch full details for each reference
            print(f"   Fetching details for {len(references)} referenced papers...")
            for ref_idx, ref in enumerate(references, 1):
                try:
                    ref_id = ref.get('paperId')
                    if not ref_id:
                        continue

                    print(f"      [{ref_idx}/{len(references)}] Fetching: {ref.get('title', 'Unknown')[:60]}...")

                    # Get full paper details
                    ref_details = get_paper_by_id(ref_id)

                    # Add delay after API call
                    time.sleep(3)

                    if ref_details:
                        # Add reference under this ICLR paper
                        iclr_paper_data['references'].append({
                            'paper_type': 'REFERENCED',
                            'title': ref_details.get('title'),
                            'paperId': ref_id,
                            'year': ref_details.get('year'),
                            'abstract': ref_details.get('abstract')
                        })
                    else:
                        print(f"         Warning: Could not fetch details for {ref_id}")
                except Exception as e:
                    print(f"         Error fetching reference {ref_idx}: {e}")
                    continue

            iclr_2026_papers.append(iclr_paper_data)

            # Write to YAML incrementally after each paper
            total_references = sum(len(paper.get('references', [])) for paper in iclr_2026_papers)
            output_data = {
                'iclr_2026_papers': iclr_2026_papers,
                'summary': {
                    'total_iclr_2026_papers': len(iclr_2026_papers),
                    'total_references_fetched': total_references,
                    'last_updated': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }

            try:
                with open(output_path, 'w', encoding='utf-8') as f:
                    yaml.dump(output_data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
                print(f"   ✓ Written to {output_path.name}")
            except Exception as e:
                print(f"   Error writing to YAML file: {e}")

        else:
            print(f"   Not found")
            iclr_2026_papers.append({
                'paper_type': 'ICLR_2026',
                'title': title,
                'found': False
            })

            # Write even if not found
            total_references = sum(len(paper.get('references', [])) for paper in iclr_2026_papers)
            output_data = {
                'iclr_2026_papers': iclr_2026_papers,
                'summary': {
                    'total_iclr_2026_papers': len(iclr_2026_papers),
                    'total_references_fetched': total_references,
                    'last_updated': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }

            try:
                with open(output_path, 'w', encoding='utf-8') as f:
                    yaml.dump(output_data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
            except Exception as e:
                print(f"   Error writing to YAML file: {e}")

    print("\n" + "=" * 80)
    print("Search complete!")

    total_references = sum(len(paper.get('references', [])) for paper in iclr_2026_papers)
    print(f"\nFinal results in: {output_path}")
    print(f"  - {len(iclr_2026_papers)} ICLR 2026 papers")
    print(f"  - {total_references} total referenced papers")


if __name__ == "__main__":
    main()
