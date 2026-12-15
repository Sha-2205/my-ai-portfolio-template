
# AI-Powered Real Estate Listing Assistant

A Streamlit application that helps buyers find suitable properties, compare locality prices, and generate accurate property descriptions using Generative AI.

**Live Demo:** https://real-estate-listing-assistant.streamlit.app/

## 1. Overview

Finding a suitable property involves comparing several details, including locality, budget, BHK configuration, area, furnishing, and amenities. Reviewing multiple property listings manually can be time-consuming.

The AI-Powered Real Estate Listing Assistant simplifies this process by allowing users to describe their requirements in natural language, find matching properties, compare prices, and generate professional property descriptions.

The application uses Groq API for AI-powered tasks and Pandas for structured data processing, filtering, and numerical calculations.

## 2. Dataset

The application uses a structured CSV dataset stored at:

`data/property_listings.csv`

The dataset contains **165 synthetic property records across 12 localities**, exceeding the minimum dataset requirement.

### Dataset Columns

| Column | Description |
|---|---|
| `listing_id` | Unique property listing ID |
| `locality` | Property location |
| `bhk` | Number of bedrooms, halls, and kitchens |
| `area_sqft` | Built-up area in square feet |
| `price_lakhs` | Property price in lakhs |
| `furnishing` | Unfurnished, Semi, or Full |
| `amenities` | Semicolon-separated property amenities |

The dataset is created for demonstration purposes and does not represent verified live property listings.

## 3. Key Features

- **Property Dashboard:** View property statistics, average prices, area details, and locality insights.
- **CSV Upload and Preview:** Upload property datasets, validate required columns, and preview records.
- **Data Validation:** Handle empty files, missing columns, and invalid property records with appropriate error messages.
- **AI Buyer Requirement Extraction:** Convert natural-language buyer requests into structured JSON filters using Groq API.
- **Property Matching:** Filter listings based on locality, BHK, budget, furnishing, and amenities.
- **Filtered Property Cards:** Display matching properties with important details, including price per square foot.
- **AI Listing Description Generator:** Generate an attractive 70-word description for a selected property using its listed information.
- **Copy Description:** Copy the generated property description for reuse.
- **Locality Price Comparison:** Calculate price per square foot and compare a property's price with the average for its locality.
- **AI Price Explanation:** Explain whether a selected property is priced above or below its locality average.

## 4. Application Workflow

```text
Property CSV Dataset
        |
        v
CSV Upload and Validation
        |
        v
Data Processing using Pandas
        |
        v
Buyer Requirements in Natural Language
        |
        v
Groq API - JSON Filter Extraction
        |
        v
Pandas - Property Filtering
        |
        v
Matching Property Cards
        |
        v
Property Selection
        |
        v
AI Listing Description Generation
        |
        v
Locality Price Comparison
```

### AI Workflow

The application uses Groq API for understanding buyer requirements and generating property-related text.

Pandas handles CSV validation, property filtering, price-per-square-foot calculations, and locality averages.

AI-generated descriptions use only the details available in the selected property listing. The AI must not invent amenities or unsupported property information.

## 5. Prompt Files

The application uses separate prompt files for its AI features.

| Prompt File | Purpose |
|---|---|
| `buyer_requirements_prompt.txt` | Extracts buyer requirements as structured JSON filters |
| `listing_description_prompt.txt` | Generates accurate property descriptions |
| `price_comparison_prompt.txt` | Guides explanations of locality price comparisons |

These prompts help maintain consistency and ensure that generated content is based on available property information.

## 6. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| Streamlit | Web application interface |
| Pandas | CSV processing, filtering, and calculations |
| Groq API | AI-based requirement extraction and text generation |
| Altair | Data visualisation |
| python-dotenv | Environment variable management |
| CSV | Structured property dataset |

## 7. Project Structure

```text
AI-26-Real-Estate-Listing-Assistant/
│
├── app.py
├── README.md
├── test-log.md
├── requirements.txt
├── .env.example
├── .gitignore
│
├── data/
│   └── property_listings.csv
│
└── prompts/
    ├── buyer_requirements_prompt.txt
    ├── listing_description_prompt.txt
    └── price_comparison_prompt.txt
```

## 8. Installation and Setup

### Prerequisites

- Python 3
- Groq API key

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

Create a `.env` file in the project root directory.

```env
GROQ_API_KEY=your_groq_api_key
```

Replace the placeholder with your own Groq API key.

For Streamlit Community Cloud, configure the key under the application's Settings → Secrets:

```toml
GROQ_API_KEY = "your_groq_api_key"
```

**Security:** Never upload your actual API key or `.env` file to GitHub.

### Step 6: Run the Application

```bash
python -m streamlit run app.py
```

The application will open in your default browser.

## 9. Testing and Results

The application was tested using 15 test cases covering CSV validation, buyer requirement extraction, property filtering, description generation, price comparison, and error handling.

**Overall Test Result: 14 Passed, 1 Failed.**

The detailed test cases, observed results, failed test information, and prompt improvement are documented in [`test-log.md`](test-log.md).

## 10. Prompt Improvement

The listing description prompt was improved to handle properties without listed amenities.

An additional instruction was introduced to prevent the AI from generating negative or unnecessary amenity-related statements when no amenities are available.

The updated prompt was tested again to verify that descriptions focused on the available property details without inventing information.

## 11. Responsible AI

- Property descriptions are generated using information from the selected listing.
- The AI must not invent amenities, facilities, or property specifications.
- Pandas handles property filtering and numerical calculations.
- Property price comparisons are based on the available dataset.
- The application avoids guaranteed investment returns and unsupported financial claims.
- Discriminatory wording and recommendations are avoided.
- Synthetic property data is used for demonstration.
- API keys are stored securely using environment variables or Streamlit Secrets.

## 12. Deployment

The application is deployed using Streamlit Community Cloud.

**Live Application:** https://real-estate-listing-assistant.streamlit.app/

The application requires a valid Groq API key to access its AI-powered features.

## 13. Conclusion

The AI-Powered Real Estate Listing Assistant combines Generative AI with structured data processing to simplify property discovery and listing management.

It allows buyers to express their requirements naturally, identify matching properties, compare locality prices, and generate accurate property descriptions through a simple web interface.
