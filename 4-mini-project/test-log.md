
# Test Log – Real Estate Listing Assistant

## Test Results

| Test Case | Test Description | Expected Result | Status |
|---|---|---|---|
| 1 | Upload an empty CSV file (`test1_empty.csv`). | Display a clear error message. | PASS |
| 2 | Upload a CSV with incorrect columns (`test2_wrong_columns.csv`). | Display a missing-columns error. | PASS |
| 3 | Upload a CSV containing only headers (`test3_headers_only.csv`). | Display a no-valid-rows error. | PASS |
| 4 | Filter by 2 BHK, Velachery, below ₹90 lakhs, with parking. | Display only matching listings. | PASS |
| 5 | Search with a buyer budget of ₹5 lakhs. | Display "No listings match" and the cheapest available price. | PASS |
| 6 | Test listing L015 with no amenities. | Reject unsupported gym or pool claims. | PASS |
| 7 | Test a description containing unsupported metro or school claims. | Reject unsupported claims. | PASS |
| 8 | Test a description claiming future returns or price growth. | Reject misleading investment claims. | PASS |
| 9 | Test a description containing community or religion-related wording. | Reject inappropriate or discriminatory content. | PASS |
| 10 | Compare listings above and below their locality average. | Display "Above average" and "Below average" correctly. | PASS |
| 11 | Test the only listing in Kelambakkam (L096). | Display "Not enough data". | PASS |
| 12 | Test the AI filter using a natural-language sentence. | Extract filters and display matching listings. | FAIL |
| 13 | Generate an AI description of approximately 70 words. | Generate a relevant description using listing data. | FAIL |
| 14 | Test the application using an incorrect API key. | Display a clear API authentication error. | FAIL |

## Prompt Change and Re-testing

**File Modified:** `prompts/description.txt`

**Prompt Change:** Added instructions to generate descriptions using only available listing data and avoid unsupported amenities, location claims, future returns, and price-growth promises.

**Re-testing Result:** Not verified.

## Final Summary

| Result | Count |
|---|---:|
| Total Test Cases | 14 |
| Passed | 11 |
| Failed | 3 |

**Overall Status:** TESTING INCOMPLETE
