# AI-Powered Real Estate Listing Assistant

A Streamlit application that helps buyers find suitable properties, compare locality prices, and generate property descriptions using Generative AI.

**Live Demo:** [https://real-estate-listing.streamlit.app/](https://real-estate-listing.streamlit.app/)

## 1. Project Information

| **Detail** | **Information** |
|---|---|
| **Name** | Harsha V |
| **Course** | Generative AI Placement Training Programme, T.I.M.E. (Triumphant Institute of Management Education) |
| **Skill Name:** | Generative AI and LLMs |
| **Project** | AI-Powered Real Estate Listing Assistant |

### Skills Learned

- **Python Programming:** Building application logic and handling data.
- **Streamlit:** Developing an interactive web application with file upload, tabs, metrics, and charts.
- **Pandas:** Cleaning CSV data, filtering property listings, and calculating price-per-square-foot and locality averages.
- **Generative AI and Groq API:** Integrating a language model for buyer requirement extraction and property-related text generation.
- **Prompt Engineering:** Designing prompts for JSON filter extraction, listing descriptions, and price comparison explanations.
- **Data Validation:** Validating uploaded CSV records and checking AI-generated descriptions against listing facts.
- **Testing and Debugging:** Testing input validation, property filtering, AI responses, and error handling.
- **Environment Configuration:** Managing API credentials through environment variables and Streamlit Secrets.

## 2. Overview

Finding a suitable property involves comparing several details, including locality, budget, BHK configuration, area, furnishing, and amenities. Reviewing multiple property listings manually can be time-consuming.

The AI-Powered Real Estate Listing Assistant simplifies this process by allowing users to upload property listings, describe their requirements in natural language, find matching properties, compare prices, and generate property descriptions.

The application uses the Groq API for AI-powered tasks and Pandas for structured data processing, filtering, validation, and numerical calculations.

## 3. Dataset

The application includes a sample CSV dataset stored at:

`data/property_listings.csv`

The current dataset contains **96 property records across 9 localities**. The records use listing IDs from `L001` to `L096`.

### Dataset Columns

| **Column** | **Description** |
|---|---|
| `listing_id` | Unique property listing ID |
| `locality` | Property location |
| `bhk` | Number of bedrooms, halls, and kitchens |
| `area_sqft` | Property area in square feet |
| `price_lakhs` | Property price in lakhs |
| `furnishing` | Furnishing status: Unfurnished, Semi, or Full |
| `amenities` | Semicolon-separated property amenities |

The application also allows users to upload another CSV file containing the required columns. The included sample data is for demonstration and does not represent verified live property listings.

## 4. Key Features

- **CSV Upload and Preview:** Upload a property dataset and preview the records in the application.
- **Data Validation:** Check required columns, handle empty or invalid files, and skip rows with invalid required values.
- **AI Buyer Requirement Extraction:** Convert natural-language buyer requests into structured JSON filters using the Groq API.
- **Property Matching:** Filter listings by locality, BHK, minimum or maximum budget, furnishing, and amenities.
- **Filtered Property Cards:** Display matching listings with price, BHK, area, furnishing, amenities, and price per square foot.
- **AI Listing Description Generator:** Generate a property description using the selected listing's available facts. The application requests a 70-word description and checks that it is within the validator's accepted 60–80 word range.
- **Description Validation:** Check generated text for unsupported amenities, locations, features, numbers, future price or return claims, and discriminatory wording. The application retries generation when validation finds problems.
- **Copy Description:** Copy the generated property description using the copy button.
- **Locality Price Comparison:** Calculate the listing's price per square foot and compare it with the average for its locality.
- **AI Price Explanation:** Generate a short explanation based on the calculated comparison and its verdict.
- **Locality Average Chart:** Display locality-level average prices per square foot.

## 5. Application Workflow

```text
Property CSV Dataset
        |
        v
CSV Upload and Validation
        |
        v
Data Preview and Processing using Pandas
        |
        v
Buyer Requirements in Natural Language
        |
        v
Groq API - JSON Filter Extraction
        |
        v
Filter Validation using Python
        |
        v
Pandas - Property Filtering
        |
        v
Matching Property Cards
        |
        v
Select a Property
        |
        +-----------------------------+
        |                             |
        v                             v
AI Listing Description       Locality Price Comparison
Generation and Validation    using Pandas Calculations
        |                             |
        v                             v
Copy Description            AI Price Explanation
```

### AI Workflow

The application uses the Groq API for three AI tasks:

1. **Buyer requirement extraction:** Understands the buyer's sentence and returns JSON filters for BHK, budget, locality, furnishing, and amenities.
2. **Listing description generation:** Creates a description using facts supplied from the selected property.
3. **Price comparison explanation:** Explains the supplied price comparison and verdict in simple language.

Pandas and Python handle CSV validation, property filtering, price-per-square-foot calculations, locality averages, and description checks. The numerical verdict is calculated by the application, not decided by the AI.

## 6. Prompt Files

The application uses separate prompt files for its AI features.

| **Prompt File** | **Purpose** |
|---|---|
| `prompts/filters.txt` | Extracts buyer requirements as structured JSON filters. |
| `prompts/description.txt` | Generates property descriptions using only the supplied listing facts. |
| `prompts/compare.txt` | Guides explanations of the listing's price comparison with its locality average. |

These prompts help keep each AI task separate and guide the model to use the information provided by the application.

## 7. Technology Stack

| **Technology** | **Purpose** |
|---|---|
| Python | Application logic and data handling |
| Streamlit | Web application interface |
| Pandas | CSV processing, filtering, and numerical calculations |
| Groq API | AI-based requirement extraction and text generation |
| python-dotenv | Loading environment variables |
| CSV | Structured property dataset |

## 8. Project Structure

```text
Real-estate-listing-assistant/
│
├── app.py
├── logic.py
├── README.md
├── test-log.md
├── requirements.txt
├── .env.example
├── .gitignore
│
├── .streamlit/
│   └── config.toml
│
├── data/
│   └── property_listings.csv
│
├── prompts/
│   ├── filters.txt
│   ├── description.txt
│   └── compare.txt
│
└── test_files/
    ├── test1_empty.csv
    ├── test2_wrong_columns.csv
    ├── test3_headers_only.csv
    └── test4_no_amenities.csv
```

## 9. Installation and Setup

### Prerequisites

- Python 3
- A Groq API key

### Step 1: Open the Project Folder

Open the project directory in VS Code or a terminal.

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 3: Activate the Environment

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure the Groq API Key

Create a `.env` file in the project root directory and add your credentials:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

The application uses `openai/gpt-oss-20b` as its default model when `GROQ_MODEL` is not configured.

For Streamlit Community Cloud, add the following under the application's **Settings → Secrets**:

```toml
GROQ_API_KEY = "your_groq_api_key"
GROQ_MODEL = "openai/gpt-oss-20b"
```

**Security:** Never upload your actual `.env` file or expose your API key in source code or GitHub. The `.env.example` file contains placeholder values only.

### Step 6: Run the Application

```bash
python -m streamlit run app.py
```

The application will open in your default browser. Upload `data/property_listings.csv` through the CSV uploader to explore the sample listings.

## 10. Testing and Results

The test log records **14 test cases** covering CSV validation, property filtering, description validation, locality price comparison, and AI/API behaviour.

**Overall Test Result: 11 Passed, 3 Failed.**

| **Result** | **Count** |
|---|---:|
| Total test cases | 14 |
| Passed | 11 |
| Failed | 3 |

The three failed cases recorded in `test-log.md` are:

1. Natural-language AI buyer filter extraction.
2. AI property description generation.
3. Handling an incorrect Groq API key.

The detailed test descriptions, expected results, and prompt re-testing status are available in [`test-log.md`](test-log.md).

**Overall Status: Testing Incomplete.** The failed cases require correction and re-testing.

## 11. Prompt Improvement

The project test log records a change to `prompts/description.txt`.

The prompt was updated to instruct the AI to use only the available listing information and avoid unsupported amenities, location claims, future returns, and price-growth promises.

The test log marks the re-testing result as **Not verified**. Further testing is required to confirm the effect of this prompt change.

## 12. Responsible AI

- Property descriptions are generated using information supplied from the selected listing.
- The description validator checks for unsupported amenities, locations, property features, and numbers.
- The application checks for future price-growth or returns claims and discriminatory wording.
- Buyer filters are validated against values available in the uploaded dataset.
- Pandas handles property filtering and numerical calculations.
- The price comparison explanation uses the calculated verdict and values supplied by the application.
- Locality price comparisons are estimates based only on the uploaded listings. They are not formal property valuations or predictions.
- Synthetic sample data is used for demonstration.
- API keys should be stored securely using environment variables or Streamlit Secrets.

## 13. Deployment

The application is deployed using Streamlit Community Cloud.

**Live Application:** [https://real-estate-listing.streamlit.app/](https://real-estate-listing.streamlit.app/)

A valid Groq API key must be configured in the deployment's Streamlit Secrets for the AI-powered features to work.

## 14. Conclusion

The AI-Powered Real Estate Listing Assistant combines Generative AI with structured data processing to simplify property discovery and listing management.

It allows users to upload property data, express buyer requirements naturally, identify matching listings, compare locality prices, and generate property descriptions. By combining AI-generated text with Pandas-based calculations and validation checks, the application aims to keep its results grounded in the available property information.
