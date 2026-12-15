
# Test Report and Prompt Improvement

## 1. Project Information

| Item | Details |
|---|---|
| Project | AI-Powered Real Estate Listing Assistant |
| Main File | `app.py` |
| Test Date | 15 December 2026 |
| Python Version | 3.12 |
| Streamlit Version | 1.68.0 |
| Pandas Version | 3.1.2 |
| AI Provider | Groq API |
| Dataset | 165 synthetic property records |
| Localities Covered | 12 |

## 2. Test Summary

A total of 15 test cases were conducted to evaluate CSV validation, buyer requirement extraction, property filtering, AI-generated descriptions, price comparison, error handling, and application navigation.

| Test Case | Description | Result |
|---|---|---|
| TC-01 | Valid CSV upload | Yes |
| TC-02 | Empty CSV upload | Yes |
| TC-03 | Missing required CSV columns | Yes |
| TC-04 | Buyer requirement extraction | Yes |
| TC-05 | Budget below available property prices | Yes |
| TC-06a | No matching property with one amenity | Yes |
| TC-06b | No matching property with multiple amenities | No |
| TC-07 | Listing without amenities | Yes |
| TC-08 | AI listing description generation | Yes |
| TC-09 | Unsupported amenity detection | Yes |
| TC-10 | Locality price comparison | Yes |
| TC-11 | Duplicate ID and invalid BHK validation | Yes |
| TC-12 | Invalid AI response handling | Yes |
| TC-13 | Missing or placeholder API key handling | Yes |
| TC-14 | Application navigation and server health check | Yes |

**Overall Result:** 14 passed, 1 failed.

## 3. Failed Test Case

**Test ID:** TC-06b

**Scenario:** Buyer searches for a 4 BHK property in Tambaram under ₹50 lakhs with a swimming pool and spa.

**Expected Result:** The application should return zero matching properties without an error.

**Actual Result:** The application encountered a `KeyError: 'amenities'` when processing multiple amenity filters after the filtered dataset became empty.

**Result:** No

**Observation:** The issue occurs during multiple amenity filtering when no property records remain. It requires a correction in the property filtering logic.

## 4. Prompt Improvement

**Prompt File:** `prompts/listing_description_prompt.txt`

**Problem Identified:** When a property had no listed amenities, the AI generated negative phrases such as "without additional amenities."

**Improvement Made:** Added a prompt rule instructing the AI not to mention amenities when none are listed. The description should focus only on verified property details such as BHK, area, locality, price, and furnishing.

### Retest Results

| Validation | Before | After |
|---|---|---|
| Description validation | Yes | Yes |
| Negative amenity wording | Yes | No |
| Unsupported amenity claims | No | No |
| Factual property details | Yes | Yes |

**Outcome:** The revised prompt removed negative amenity wording while retaining verified property information.

## 5. Responsible AI Checks

| Check | Implementation | Result |
|---|---|---|
| Accurate property information | Validates property details and listed amenities | Yes |
| No unsupported amenities | Description validation checks against listing data | Yes |
| No guaranteed returns or ROI claims | Prohibited-claim validation | Yes |
| No discriminatory wording | Prompt rules and validation checks | Yes |
| No personal or confidential data | Uses synthetic property records | Yes |
| API key protection | Uses environment variables or Streamlit Secrets | Yes |

## 6. Conclusion

The application successfully completed 14 out of 15 test cases. CSV validation, AI-based requirement extraction, property descriptions, price comparison, and responsible AI checks performed as expected.

One issue remains in multiple amenity filtering when no matching properties are available. The prompt improvement also successfully prevented negative amenity wording in property descriptions.
