from __future__ import annotations

import html
import json
import os
import re
import uuid
from pathlib import Path
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    NotFoundError,
    RateLimitError,
)

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_CSV_PATH = BASE_DIR / "data" / "property_listings.csv"
PROMPTS_DIR = BASE_DIR / "prompts"

DEFAULT_GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b").strip() or "qwen/qwen3.8-27b"
FALLBACK_GROQ_MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
]
GROQ_TIMEOUT_SECONDS = 25.0

REQUIRED_COLUMNS = [
    "listing_id",
    "locality",
    "bhk",
    "area_sqft",
    "price_lakhs",
    "furnishing",
    "amenities",
]
MANDATORY_NON_NULL_COLUMNS = [
    "listing_id",
    "locality",
    "bhk",
    "area_sqft",
    "price_lakhs",
    "furnishing",
]
VALID_BHK_VALUES = {1, 2, 3, 4}
VALID_FURNISHING_MAP = {
    "unfurnished": "Unfurnished",
    "semi": "Semi",
    "semi-furnished": "Semi",
    "semi furnished": "Semi",
    "full": "Full",
    "fully furnished": "Full",
    "fully-furnished": "Full",
}

AMENITY_PATTERNS: dict[str, list[str]] = {
    "parking": [r"\bparking\b", r"\bcar\s+park\b", r"\bgarage\b", r"\bvehicle\s+park"],
    "gym": [r"\bgym\b", r"\bgymnasium\b", r"\bfitness\s+cent(?:er|re)\b", r"\bworkout\s+area\b"],
    "lift": [r"\blift\b", r"\belevator\b"],
    "security": [r"\bsecurity\b", r"\bguarded\b", r"\bwatchman\b", r"\bgated\s+community\b"],
    "power backup": [r"\bpower\s+backup\b", r"\bgenerator\b", r"\bbackup\s+power\b"],
    "swimming pool": [r"\bswimming\s+pool\b", r"\bpool\b"],
    "clubhouse": [r"\bclubhouse\b", r"\bclub\s+house\b"],
    "cctv": [r"\bcctv\b", r"\bsurveillance\b", r"\bsecurity\s+camera"],
    "rainwater harvesting": [r"\brainwater\s+harvesting\b", r"\brain\s+water\s+harvesting\b"],
    "children play area": [
        r"\bchildren(?:'s)?\s+play\s+area\b",
        r"\bplay\s+area\b",
        r"\bkids\s+play\b",
        r"\bplayground\b",
    ],
    "intercom": [r"\bintercom\b"],
    "garden": [r"\bgarden\b", r"\blandscaped\s+park\b"],
    "balcony": [r"\bbalcon(?:y|ies)\b"],
    "terrace": [r"\bterrace\b", r"\brooftop\b"],
    "wifi": [r"\bwi-?fi\b"],
    "air conditioning": [r"\bair\s+condition(?:ing|ed)\b", r"\bcentral\s+ac\b"],
    "solar": [r"\bsolar\b"],
    "jogging track": [r"\bjogging\s+track\b", r"\bwalking\s+track\b"],
    "spa / jacuzzi": [r"\bjacuzzi\b", r"\bsauna\b", r"\bspa\b"],
    "sports court": [r"\btennis\s+court\b", r"\bbadminton\b", r"\bbasketball\b"],
}

PROHIBITED_CLAIMS_PATTERNS = [
    r"\bguaranteed\s+return",
    r"\bprice\s+appreciation\b",
    r"\bhigh\s+roi\b",
    r"\bdouble\s+in\s+value\b",
    r"\bfuture\s+growth\b",
    r"\bsure\s+to\s+rise\b",
    r"\bideal\s+for\s+(?:a\s+)?(?:certain|particular|specific)\s+community\b",
]


def apply_custom_theme() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F6F8FB;
            color: #102A43;
        }
        section[data-testid="stSidebar"] {
            background-color: #0F294A;
            color: #FFFFFF;
        }
        section[data-testid="stSidebar"] * {
            color: #F0F4F8;
        }
        section[data-testid="stSidebar"] .stRadio label:hover {
            color: #93C5FD;
        }
        .hero-banner {
            background: linear-gradient(135deg, #0F294A 0%, #1B3B6F 100%);
            color: #FFFFFF;
            padding: 1.4rem 1.8rem;
            border-radius: 12px;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 14px rgba(15, 41, 74, 0.14);
        }
        .hero-banner h1 {
            margin: 0;
            font-size: 1.75rem;
            font-weight: 700;
            color: #FFFFFF;
        }
        .hero-banner p {
            margin: 0.35rem 0 0 0;
            font-size: 0.96rem;
            color: #DCE8F7;
        }
        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #D9E2EC;
            border-left: 4px solid #0F294A;
            padding: 0.9rem 1rem;
            border-radius: 10px;
            box-shadow: 0 2px 6px rgba(15, 41, 74, 0.05);
        }
        .property-card {
            background-color: #FFFFFF;
            border: 1px solid #D9E2EC;
            border-top: 4px solid #1B3B6F;
            border-radius: 10px;
            padding: 1rem 1.15rem;
            margin-bottom: 1rem;
            box-shadow: 0 2px 8px rgba(15, 41, 74, 0.06);
        }
        .property-card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 0.45rem;
        }
        .property-id {
            font-size: 0.82rem;
            font-weight: 700;
            color: #1B3B6F;
            background-color: #EBF2FA;
            padding: 0.2rem 0.55rem;
            border-radius: 999px;
        }
        .property-price {
            font-size: 1.15rem;
            font-weight: 700;
            color: #0F294A;
        }
        .property-title {
            font-size: 1.05rem;
            font-weight: 600;
            color: #102A43;
            margin-bottom: 0.35rem;
        }
        .property-meta {
            font-size: 0.88rem;
            color: #486581;
            margin-bottom: 0.55rem;
        }
        .amenity-badge {
            display: inline-block;
            background-color: #F0F4F8;
            color: #243B53;
            border: 1px solid #D9E2EC;
            border-radius: 6px;
            padding: 0.14rem 0.48rem;
            font-size: 0.78rem;
            margin: 0.14rem 0.22rem 0.14rem 0;
        }
        .section-card {
            background-color: #FFFFFF;
            border: 1px solid #D9E2EC;
            border-radius: 10px;
            padding: 1.1rem 1.25rem;
            margin-bottom: 1rem;
        }
        .requirements-card {
            background-color: #FFFFFF;
            border: 1px solid #D9E2EC;
            border-top: 4px solid #1B3B6F;
            border-radius: 10px;
            padding: 1.1rem 1.25rem;
            margin-bottom: 1.15rem;
            box-shadow: 0 2px 8px rgba(15, 41, 74, 0.06);
        }
        .req-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
            gap: 0.85rem;
            margin-bottom: 0.9rem;
        }
        .req-item {
            background-color: #F6F8FB;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 0.65rem 0.85rem;
        }
        .req-label {
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            color: #486581;
            margin-bottom: 0.2rem;
        }
        .req-value {
            font-size: 1rem;
            font-weight: 700;
            color: #0F294A;
        }
        .req-amenities-row {
            padding-top: 0.7rem;
            border-top: 1px solid #E6ECF2;
        }
        .req-empty {
            font-size: 0.88rem;
            color: #627D98;
            font-style: italic;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def parse_amenities(raw_value: Any) -> list[str]:
    if raw_value is None or (isinstance(raw_value, float) and pd.isna(raw_value)):
        return []
    text = str(raw_value).strip()
    if not text or text.lower() in {"none", "nan", "n/a", "na", "-"}:
        return []
    parts = [item.strip() for item in text.split(";") if item.strip()]
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in parts:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(item)
    return cleaned


def load_and_validate_csv(file_source: Any) -> tuple[pd.DataFrame | None, str | None]:
    try:
        df = pd.read_csv(file_source, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return None, "The CSV file is empty. Please upload a non-empty CSV with property listings."
    except UnicodeDecodeError:
        return None, "Unable to decode the file as UTF-8 CSV. Please check the file encoding."
    except pd.errors.ParserError as exc:
        return None, f"Invalid CSV formatting: {exc}"
    except FileNotFoundError:
        return None, f"Sample dataset file not found at {SAMPLE_CSV_PATH}."
    except Exception as exc:
        return None, f"Failed to read CSV file: {exc}"

    if df.empty:
        return None, "The CSV file contains column headers but no property rows."

    df.columns = [str(col).strip() for col in df.columns]

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        return (
            None,
            f"Missing required column(s): {', '.join(missing_cols)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)}.",
        )

    df = df[REQUIRED_COLUMNS].copy()
    for col in ["listing_id", "locality", "furnishing", "amenities"]:
        df[col] = df[col].astype(str).str.strip()

    for col in MANDATORY_NON_NULL_COLUMNS:
        blank_mask = df[col].astype(str).str.strip().isin(["", "nan", "NaN", "None", "null"])
        if blank_mask.any():
            bad_count = int(blank_mask.sum())
            return None, f"Column '{col}' has {bad_count} missing or empty mandatory value(s)."

    if df["listing_id"].duplicated().any():
        dup_ids = df.loc[df["listing_id"].duplicated(), "listing_id"].unique().tolist()[:5]
        return None, f"Duplicate listing_id values found (e.g., {', '.join(dup_ids)}). Each listing_id must be unique."

    df["bhk"] = pd.to_numeric(df["bhk"], errors="coerce")
    df["area_sqft"] = pd.to_numeric(df["area_sqft"], errors="coerce")
    df["price_lakhs"] = pd.to_numeric(df["price_lakhs"], errors="coerce")

    if df["bhk"].isna().any() or not df["bhk"].isin(VALID_BHK_VALUES).all():
        return None, "Column 'bhk' must contain only integer values 1, 2, 3, or 4."
    df["bhk"] = df["bhk"].astype(int)

    if df["area_sqft"].isna().any() or (df["area_sqft"] <= 0).any():
        return None, "Column 'area_sqft' must contain valid positive numbers."

    if df["price_lakhs"].isna().any() or (df["price_lakhs"] <= 0).any():
        return None, "Column 'price_lakhs' must contain valid positive numbers."

    normalized_furnishing = df["furnishing"].str.lower().map(VALID_FURNISHING_MAP)
    if normalized_furnishing.isna().any():
        bad_vals = df.loc[normalized_furnishing.isna(), "furnishing"].unique().tolist()[:5]
        return (
            None,
            f"Invalid furnishing value(s): {', '.join(bad_vals)}. "
            "Allowed values are: Unfurnished, Semi, Full.",
        )
    df["furnishing"] = normalized_furnishing

    df["amenities"] = df["amenities"].apply(lambda val: ";".join(parse_amenities(val)))
    df["price_per_sqft"] = ((df["price_lakhs"] * 100000.0) / df["area_sqft"]).round(2)

    return df, None


def compute_locality_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("locality", as_index=False)
        .agg(
            listing_count=("listing_id", "count"),
            avg_price_lakhs=("price_lakhs", "mean"),
            avg_price_per_sqft=("price_per_sqft", "mean"),
            avg_area_sqft=("area_sqft", "mean"),
        )
        .sort_values(by="avg_price_per_sqft", ascending=False)
        .reset_index(drop=True)
    )
    summary["avg_price_lakhs"] = summary["avg_price_lakhs"].round(2)
    summary["avg_price_per_sqft"] = summary["avg_price_per_sqft"].round(2)
    summary["avg_area_sqft"] = summary["avg_area_sqft"].round(1)
    return summary


def filter_properties(
    df: pd.DataFrame,
    locality: str | None = None,
    bhk: int | None = None,
    max_budget_lakhs: float | None = None,
    furnishing: str | None = None,
    required_amenities: list[str] | None = None,
) -> pd.DataFrame:
    filtered = df.copy()

    if locality and locality != "All":
        filtered = filtered[filtered["locality"].str.lower() == locality.strip().lower()]

    if bhk is not None:
        filtered = filtered[filtered["bhk"] == int(bhk)]

    if max_budget_lakhs is not None:
        filtered = filtered[filtered["price_lakhs"] <= float(max_budget_lakhs)]

    if furnishing and furnishing != "All":
        filtered = filtered[filtered["furnishing"].str.lower() == furnishing.strip().lower()]

    if required_amenities:
        for amenity in required_amenities:
            amenity_clean = amenity.strip().lower()
            if not amenity_clean:
                continue
            filtered = filtered[
                filtered["amenities"].apply(
                    lambda cell: any(
                        amenity_clean in item.lower() or item.lower() in amenity_clean
                        for item in parse_amenities(cell)
                    )
                )
            ]

    return filtered.reset_index(drop=True)


def get_unique_amenities(df: pd.DataFrame) -> list[str]:
    amenities_set: set[str] = set()
    for raw in df["amenities"]:
        amenities_set.update(parse_amenities(raw))
    return sorted(amenities_set)


def compute_locality_comparison(df: pd.DataFrame, listing_id: str) -> dict[str, Any]:
    row = df.loc[df["listing_id"] == listing_id].iloc[0]
    locality = row["locality"]
    locality_df = df[df["locality"] == locality]

    prop_ppsf = round(float(row["price_per_sqft"]), 2)
    avg_ppsf = round(float(locality_df["price_per_sqft"].mean()), 2)
    listing_count = int(len(locality_df))

    diff_inr = round(prop_ppsf - avg_ppsf, 2)
    pct_diff = round((diff_inr / avg_ppsf) * 100.0, 2) if avg_ppsf > 0 else 0.0

    if abs(diff_inr) < 0.01:
        status = "Equal to"
    elif diff_inr > 0:
        status = "Above"
    else:
        status = "Below"

    return {
        "listing_id": str(row["listing_id"]),
        "locality": str(locality),
        "bhk": int(row["bhk"]),
        "area_sqft": int(row["area_sqft"]),
        "price_lakhs": float(row["price_lakhs"]),
        "property_price_per_sqft": prop_ppsf,
        "locality_avg_price_per_sqft": avg_ppsf,
        "locality_listing_count": listing_count,
        "sqft_diff": diff_inr,
        "sqft_diff_abs": round(abs(diff_inr), 2),
        "percentage_diff": pct_diff,
        "percentage_diff_abs": round(abs(pct_diff), 2),
        "comparison_status": status,
    }


def read_config_value(key_name: str, default: str = "") -> str:
    try:
        if key_name in st.secrets:
            secret_val = str(st.secrets[key_name]).strip()
            if secret_val:
                return secret_val
    except Exception:
        pass
    return os.getenv(key_name, default).strip() or default


def get_groq_api_key() -> str | None:
    key = read_config_value("GROQ_API_KEY")
    if not key or key == "your_groq_api_key_here":
        return None
    return key


def get_configured_model() -> str:
    return read_config_value("GROQ_MODEL", DEFAULT_GROQ_MODEL)


def load_prompt_template(filename: str) -> tuple[str | None, str | None]:
    prompt_path = PROMPTS_DIR / filename
    if not prompt_path.exists():
        return None, f"Prompt template file missing: {prompt_path}"
    try:
        return prompt_path.read_text(encoding="utf-8"), None
    except Exception as exc:
        return None, f"Unable to read prompt template {filename}: {exc}"


def call_groq_llm(
    prompt_text: str, temperature: float = 0.2, max_tokens: int = 2048
) -> tuple[str | None, str | None]:
    api_key = get_groq_api_key()
    if not api_key:
        return (
            None,
            "AI service API key is missing. Please configure the API key in a local `.env` file or "
            "Streamlit Secrets (`st.secrets`) to use AI features.",
        )

    configured_model = get_configured_model()
    candidate_models = [configured_model] + [
        model for model in FALLBACK_GROQ_MODELS if model != configured_model
    ]

    client = Groq(api_key=api_key, timeout=GROQ_TIMEOUT_SECONDS, max_retries=1)
    response = None
    last_not_found_model: str | None = None

    for model_name in candidate_models:
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt_text}],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            break
        except NotFoundError:
            last_not_found_model = model_name
            continue
        except AuthenticationError:
            return None, "AI service authentication failed. Please verify your API key."
        except RateLimitError:
            return None, "AI service rate limit reached. Please wait a few seconds and try again."
        except APITimeoutError:
            return None, "AI service request timed out. Please try again."
        except APIConnectionError:
            return None, "Could not connect to the AI service. Please check your internet connection."
        except APIStatusError as exc:
            return None, f"AI service returned an error (status {exc.status_code}). Please try again later."
        except Exception as exc:
            return None, f"Unexpected error while calling the AI service: {exc}"

    if response is None:
        return (
            None,
            f"Configured AI model '{last_not_found_model}' was not found (404), and fallback models "
            "were unavailable. Please check available models.",
        )

    try:
        content = response.choices[0].message.content
    except (AttributeError, IndexError, TypeError):
        return None, "Received an invalid or empty response structure from the AI service."

    if not content or not content.strip():
        return None, "AI service returned an empty response."

    return content.strip(), None


def parse_buyer_requirements(
    raw_response: str, available_localities: list[str]
) -> tuple[dict[str, Any] | None, str | None]:
    cleaned = raw_response.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if match:
        cleaned = match.group(0)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return None, "AI returned invalid JSON for buyer requirements. Please rephrase your query or try again."

    if not isinstance(data, dict):
        return None, "AI response JSON must be an object containing filter fields."

    locality_raw = data.get("locality")
    locality: str | None = None
    if isinstance(locality_raw, str) and locality_raw.strip():
        candidate = locality_raw.strip()
        locality_lookup = {loc.lower(): loc for loc in available_localities}
        locality = locality_lookup.get(candidate.lower(), candidate)

    bhk_raw = data.get("bhk")
    bhk: int | None = None
    if bhk_raw is not None and str(bhk_raw).strip() != "":
        try:
            bhk_int = int(bhk_raw)
            if bhk_int not in VALID_BHK_VALUES:
                return None, f"Extracted BHK value ({bhk_int}) is outside supported range (1-4)."
            bhk = bhk_int
        except (ValueError, TypeError):
            return None, f"Extracted BHK value '{bhk_raw}' is not a valid integer."

    budget_raw = data.get("max_budget_lakhs")
    max_budget: float | None = None
    if budget_raw is not None and str(budget_raw).strip() != "":
        try:
            max_budget = float(budget_raw)
            if max_budget <= 0:
                return None, "Extracted maximum budget must be greater than zero."
        except (ValueError, TypeError):
            return None, f"Extracted budget '{budget_raw}' is not a valid number."

    furnishing_raw = data.get("furnishing")
    furnishing: str | None = None
    if isinstance(furnishing_raw, str) and furnishing_raw.strip():
        mapped = VALID_FURNISHING_MAP.get(furnishing_raw.strip().lower())
        if mapped:
            furnishing = mapped

    amenities_raw = data.get("required_amenities", [])
    required_amenities: list[str] = []
    if amenities_raw is not None:
        if not isinstance(amenities_raw, list):
            return None, "Extracted 'required_amenities' must be a list."
        for item in amenities_raw:
            if isinstance(item, str) and item.strip():
                required_amenities.append(item.strip())

    validated = {
        "locality": locality,
        "bhk": bhk,
        "max_budget_lakhs": max_budget,
        "furnishing": furnishing,
        "required_amenities": required_amenities,
    }
    return validated, None


def validate_listing_description(
    description: str,
    row: pd.Series,
    all_localities: list[str],
) -> tuple[bool, list[str]]:
    issues: list[str] = []
    normalized_text = (
        description.replace("\u2011", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u202f", " ")
        .replace("\xa0", " ")
    )
    text_lower = normalized_text.lower()
    row_amenities = [item.lower() for item in parse_amenities(row["amenities"])]

    for concept, patterns in AMENITY_PATTERNS.items():
        if not any(re.search(pat, text_lower) for pat in patterns):
            continue

        is_allowed = any(
            concept == listed
            or concept in listed
            or listed in concept
            or (concept == "spa / jacuzzi" and ("jacuzzi" in listed or "spa" in listed or "sauna" in listed))
            or (concept == "sports court" and any(k in listed for k in ("tennis", "badminton", "basketball")))
            for listed in row_amenities
        )
        if not is_allowed:
            issues.append(f"Mentions unsupported amenity: '{concept}'.")

    if not row_amenities and re.search(
        r"\b(?:modern|luxury|world-class|essential|various|great)\s+(?:amenities|facilities)\b",
        text_lower,
    ):
        issues.append("Uses vague amenity phrasing even though the listing has no listed amenities.")

    expected_bhk = int(row["bhk"])
    for found_bhk in re.findall(r"\b(\d+)\s*-?\s*bhk\b", text_lower):
        if int(found_bhk) != expected_bhk:
            issues.append(f"Incorrect BHK mentioned ({found_bhk} BHK instead of {expected_bhk} BHK).")

    expected_locality = str(row["locality"]).strip().lower()
    for loc in all_localities:
        loc_lower = loc.strip().lower()
        if loc_lower != expected_locality and re.search(rf"\b{re.escape(loc_lower)}\b", text_lower):
            issues.append(f"Mentions a different locality '{loc}' instead of '{row['locality']}'.")

    furnishing_conflicts = {
        "unfurnished": (
            r"\bsemi[-\s]?furnished\b|\bfully[-\s]?furnished\b",
            "Contradicts 'Unfurnished' status.",
        ),
        "semi": (
            r"\bunfurnished\b|\bfully[-\s]?furnished\b",
            "Contradicts 'Semi' furnishing status.",
        ),
        "full": (
            r"\bunfurnished\b|\bsemi[-\s]?furnished\b",
            "Contradicts 'Full' furnishing status.",
        ),
    }
    expected_furnishing = str(row["furnishing"]).strip().lower()
    if expected_furnishing in furnishing_conflicts:
        conflict_pattern, conflict_msg = furnishing_conflicts[expected_furnishing]
        if re.search(conflict_pattern, text_lower):
            issues.append(conflict_msg)

    expected_area = float(row["area_sqft"])
    for area_str in re.findall(r"(\d[\d,]*)\s*(?:sq\.?\s*ft|sqft|square\s+feet)", text_lower):
        num = float(area_str.replace(",", ""))
        if abs(num - expected_area) > 1.0:
            issues.append(f"Incorrect area ({num:.0f} sq ft instead of {expected_area:.0f} sq ft).")

    expected_price = float(row["price_lakhs"])
    for price_str in re.findall(r"(\d+(?:\.\d+)?)\s*(?:lakh|lakhs)\b", text_lower):
        num = float(price_str)
        if abs(num - expected_price) > 0.2:
            issues.append(f"Incorrect price ({num} Lakhs instead of {expected_price} Lakhs).")

    for pat in PROHIBITED_CLAIMS_PATTERNS:
        if re.search(pat, text_lower):
            issues.append("Contains prohibited future price growth or discriminatory claim.")

    return len(issues) == 0, issues


def validate_comparison_explanation(explanation: str) -> tuple[bool, list[str]]:
    issues: list[str] = []
    text_lower = explanation.lower()
    for pat in PROHIBITED_CLAIMS_PATTERNS:
        if re.search(pat, text_lower):
            issues.append("Explanation includes prohibited future price or investment return claim.")
    return len(issues) == 0, issues


def render_property_cards(df: pd.DataFrame, columns_per_row: int = 2) -> None:
    records = df.to_dict(orient="records")
    for idx in range(0, len(records), columns_per_row):
        cols = st.columns(columns_per_row)
        for col, item in zip(cols, records[idx : idx + columns_per_row]):
            amenities_list = parse_amenities(item["amenities"])
            if amenities_list:
                badges_html = "".join(
                    f"<span class='amenity-badge'>{a}</span>" for a in amenities_list
                )
            else:
                badges_html = "<span class='amenity-badge'>No listed amenities</span>"

            card_html = f"""
            <div class="property-card">
                <div class="property-card-header">
                    <span class="property-id">{item['listing_id']}</span>
                    <span class="property-price">₹ {item['price_lakhs']:.1f} Lakhs</span>
                </div>
                <div class="property-title">{item['bhk']} BHK in {item['locality']}</div>
                <div class="property-meta">
                    Built-up Area: <strong>{int(item['area_sqft']):,} sq ft</strong> &nbsp;|&nbsp;
                    ₹ <strong>{item['price_per_sqft']:,.0f}/sq ft</strong> &nbsp;|&nbsp;
                    Furnishing: <strong>{item['furnishing']}</strong>
                </div>
                <div>{badges_html}</div>
            </div>
            """
            col.markdown(card_html, unsafe_allow_html=True)


def render_extracted_requirements(extracted: dict[str, Any]) -> None:
    locality = extracted.get("locality")
    locality_display = html.escape(str(locality)) if locality else "Any Locality"

    bhk = extracted.get("bhk")
    bhk_display = f"{int(bhk)} BHK" if bhk is not None else "Any"

    budget = extracted.get("max_budget_lakhs")
    if budget is not None:
        budget_float = float(budget)
        if budget_float.is_integer():
            budget_display = f"₹ {int(budget_float):,} Lakhs"
        else:
            budget_display = f"₹ {budget_float:,.2f} Lakhs"
    else:
        budget_display = "Any Budget"

    furnishing = extracted.get("furnishing")
    furnishing_display = html.escape(str(furnishing)) if furnishing else "Any"

    amenities = extracted.get("required_amenities") or []
    if amenities:
        amenities_html = "".join(
            f"<span class='amenity-badge'>{html.escape(str(item))}</span>"
            for item in amenities
        )
    else:
        amenities_html = "<span class='req-empty'>No specific amenities requested</span>"

    card_html = f"""
    <div class="requirements-card">
        <div class="req-grid">
            <div class="req-item">
                <div class="req-label">Preferred Locality</div>
                <div class="req-value">{locality_display}</div>
            </div>
            <div class="req-item">
                <div class="req-label">Configuration</div>
                <div class="req-value">{bhk_display}</div>
            </div>
            <div class="req-item">
                <div class="req-label">Maximum Budget</div>
                <div class="req-value">{budget_display}</div>
            </div>
            <div class="req-item">
                <div class="req-label">Furnishing</div>
                <div class="req-value">{furnishing_display}</div>
            </div>
        </div>
        <div class="req-amenities-row">
            <div class="req-label" style="margin-bottom: 0.4rem;">Required Amenities</div>
            <div>{amenities_html}</div>
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)


def render_copyable_description_card(description_text: str, listing_id: str) -> None:
    uid = uuid.uuid4().hex[:10]
    text_id = f"desc-text-{uid}"
    btn_id = f"desc-copy-btn-{uid}"
    escaped_text = html.escape(description_text)
    escaped_id = html.escape(str(listing_id))

    card_html = f"""
    <div style="
        background-color: #FFFFFF;
        border: 1px solid #D9E2EC;
        border-top: 4px solid #1B3B6F;
        border-radius: 10px;
        padding: 1.15rem 1.35rem;
        box-shadow: 0 2px 8px rgba(15, 41, 74, 0.06);
        width: 100%;
        box-sizing: border-box;
        font-family: inherit;
    ">
        <div style="
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            padding-bottom: 0.7rem;
            margin-bottom: 0.85rem;
            border-bottom: 1px solid #E6ECF2;
        ">
            <span style="
                font-size: 0.85rem;
                font-weight: 700;
                color: #1B3B6F;
                background-color: #EBF2FA;
                padding: 0.25rem 0.65rem;
                border-radius: 999px;
            ">Listing {escaped_id}</span>
            <button id="{btn_id}" type="button" style="
                background-color: #0F294A;
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                padding: 0.42rem 0.9rem;
                font-size: 0.86rem;
                font-weight: 600;
                cursor: pointer;
                display: inline-flex;
                align-items: center;
                gap: 0.35rem;
                transition: background-color 0.15s ease;
                white-space: nowrap;
            ">Copy</button>
        </div>
        <div id="{text_id}" style="
            color: #102A43;
            font-size: 1rem;
            line-height: 1.7;
            white-space: pre-wrap;
            overflow-wrap: break-word;
            word-break: normal;
            margin: 0;
        ">{escaped_text}</div>
    </div>
    <script>
    (function() {{
        const btn = document.getElementById("{btn_id}");
        const textEl = document.getElementById("{text_id}");
        if (!btn || !textEl) return;

        function fallbackCopy(text) {{
            const ta = document.createElement("textarea");
            ta.value = text;
            ta.setAttribute("readonly", "");
            ta.style.position = "fixed";
            ta.style.left = "-9999px";
            ta.style.top = "0";
            document.body.appendChild(ta);
            ta.select();
            let ok = false;
            try {{
                ok = document.execCommand("copy");
            }} catch (e) {{
                ok = false;
            }}
            document.body.removeChild(ta);
            return ok;
        }}

        function showCopied() {{
            btn.textContent = "✓ Copied";
            btn.style.backgroundColor = "#157347";
            setTimeout(function() {{
                btn.textContent = "Copy";
                btn.style.backgroundColor = "#0F294A";
            }}, 2000);
        }}

        btn.addEventListener("mouseenter", function() {{
            if (btn.textContent === "Copy") {{
                btn.style.backgroundColor = "#1B3B6F";
            }}
        }});
        btn.addEventListener("mouseleave", function() {{
            if (btn.textContent === "Copy") {{
                btn.style.backgroundColor = "#0F294A";
            }}
        }});

        btn.addEventListener("click", function() {{
            const textToCopy = textEl.textContent || "";
            if (navigator.clipboard && window.isSecureContext) {{
                navigator.clipboard.writeText(textToCopy).then(showCopied).catch(function() {{
                    if (fallbackCopy(textToCopy)) showCopied();
                }});
            }} else {{
                if (fallbackCopy(textToCopy)) showCopied();
            }}
        }});
    }})();
    </script>
    """
    st.html(card_html, width="stretch", unsafe_allow_javascript=True)


def render_dashboard(df: pd.DataFrame) -> None:
    st.subheader("📊 Portfolio Dashboard")
    st.caption("All counts, averages, and distributions below are computed directly from the active listings.")

    total_properties = int(len(df))
    avg_price = float(df["price_lakhs"].mean())
    avg_area = float(df["area_sqft"].mean())
    num_localities = int(df["locality"].nunique())

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Properties", f"{total_properties}")
    c2.metric("Average Price", f"₹ {avg_price:.2f} L")
    c3.metric("Average Area", f"{avg_area:,.0f} sq ft")
    c4.metric("Available Localities", f"{num_localities}")

    st.markdown("---")
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("#### Property Distribution by BHK")
        bhk_counts = (
            df["bhk"]
            .value_counts()
            .sort_index()
            .rename_axis("BHK")
            .reset_index(name="Listings")
        )
        bhk_counts["BHK Label"] = bhk_counts["BHK"].astype(str) + " BHK"
        bhk_chart = (
            alt.Chart(bhk_counts)
            .mark_bar(color="#1B3B6F", cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
            .encode(
                x=alt.X("BHK Label:N", title="Configuration", sort=None),
                y=alt.Y("Listings:Q", title="Number of Listings"),
                tooltip=["BHK Label", "Listings"],
            )
            .properties(height=320)
        )
        st.altair_chart(bhk_chart, width="stretch")

    with chart_col2:
        st.markdown("#### Price Distribution (₹ Lakhs)")
        price_chart = (
            alt.Chart(df)
            .mark_bar(color="#0F294A", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("price_lakhs:Q", bin=alt.Bin(maxbins=16), title="Price Range (₹ Lakhs)"),
                y=alt.Y("count():Q", title="Number of Listings"),
                tooltip=[
                    alt.Tooltip("price_lakhs:Q", bin=alt.Bin(maxbins=16), title="Price Bucket (Lakhs)"),
                    alt.Tooltip("count():Q", title="Listings"),
                ],
            )
            .properties(height=320)
        )
        st.altair_chart(price_chart, width="stretch")

    st.markdown("#### Locality Summary")
    locality_summary = compute_locality_summary(df)
    st.dataframe(
        locality_summary.rename(
            columns={
                "locality": "Locality",
                "listing_count": "Listings",
                "avg_price_lakhs": "Avg Price (₹ Lakhs)",
                "avg_price_per_sqft": "Avg Price / sq ft (₹)",
                "avg_area_sqft": "Avg Area (sq ft)",
            }
        ),
        width="stretch",
        hide_index=True,
    )


def render_csv_upload_and_preview(df: pd.DataFrame) -> None:
    st.subheader("📂 CSV Upload & Data Preview")
    st.write(
        "Upload your own property listings CSV file, or explore the preloaded synthetic dataset "
        "(`data/property_listings.csv`)."
    )

    with st.expander("Required CSV Schema", expanded=False):
        st.markdown(
            """
            - `listing_id`: Unique property identifier (e.g., `PROP-001`)
            - `locality`: Indian locality name (e.g., `Velachery`)
            - `bhk`: Integer `1`, `2`, `3`, or `4`
            - `area_sqft`: Built-up area in square feet (positive number)
            - `price_lakhs`: Property price in lakhs (positive number)
            - `furnishing`: `Unfurnished`, `Semi`, or `Full`
            - `amenities`: Semicolon-separated list (e.g., `Parking;Gym;Lift`), or blank if none
            """
        )

    uploaded_file = st.file_uploader(
        "Upload Property Listings CSV",
        type=["csv"],
        help="Upload a CSV with the 7 mandatory columns. Leave empty to use the sample dataset.",
    )

    if uploaded_file is not None:
        if uploaded_file.size == 0:
            st.error("The uploaded CSV file is empty (0 bytes). Please upload a valid CSV file.")
        else:
            parsed_df, err_msg = load_and_validate_csv(uploaded_file)
            if err_msg:
                st.error(f"CSV Validation Error: {err_msg}")
                st.info("Keeping the previously loaded valid dataset active so you can continue working.")
            elif parsed_df is not None:
                st.session_state["active_df"] = parsed_df
                st.session_state["dataset_label"] = f"Uploaded CSV ({uploaded_file.name})"
                df = parsed_df
                st.success(f"Loaded {len(df)} valid property listings from `{uploaded_file.name}`.")

    if st.session_state.get("dataset_label", "").startswith("Uploaded CSV"):
        if st.button("Reset to Default Sample CSV"):
            sample_df, sample_err = load_and_validate_csv(SAMPLE_CSV_PATH)
            if sample_err:
                st.error(sample_err)
            elif sample_df is not None:
                st.session_state["active_df"] = sample_df
                st.session_state["dataset_label"] = "Sample Dataset (data/property_listings.csv)"
                st.rerun()

    st.markdown(f"**Active Dataset:** `{st.session_state.get('dataset_label')}` — **{len(df)}** properties")

    st.markdown("#### Property Listings Data (with calculated `price_per_sqft`)")
    st.dataframe(df, width="stretch", hide_index=True)

    st.markdown("#### Average Price & Listing Count by Locality")
    loc_summary = compute_locality_summary(df)
    st.dataframe(
        loc_summary.rename(
            columns={
                "locality": "Locality",
                "listing_count": "Number of Listings",
                "avg_price_lakhs": "Average Price (₹ Lakhs)",
                "avg_price_per_sqft": "Average Price per sq ft (₹)",
                "avg_area_sqft": "Average Area (sq ft)",
            }
        ),
        width="stretch",
        hide_index=True,
    )


def render_ai_buyer_search(df: pd.DataFrame) -> None:
    st.subheader("🤖 AI Buyer Requirement Extraction")
    st.write(
        "Describe your property preferences naturally, and let AI identify your requirements to find matching properties from available listings."
    )

    sample_queries = [
        "I need a 2 BHK apartment in Velachery under 80 lakhs with parking and a gym.",
        "Looking for a 3 BHK in Anna Nagar under 2.5 crore with lift and security.",
        "Find a 1 BHK in Tambaram under 20 lakhs.",
    ]
    st.caption("Try an example query:")
    ex_cols = st.columns(len(sample_queries))
    for i, query_text in enumerate(sample_queries):
        if ex_cols[i].button(f"Example {i + 1}", key=f"ex_query_{i}", width="stretch"):
            st.session_state["buyer_query_input"] = query_text

    buyer_query = st.text_area(
        "Buyer Requirements",
        key="buyer_query_input",
        placeholder="e.g., I need a 2 BHK apartment in Velachery under 80 lakhs with parking and a gym.",
        height=95,
    )

    if st.button("Extract Requirements & Find Matches", type="primary"):
        if not buyer_query or not buyer_query.strip():
            st.warning("Please enter a buyer requirement sentence first.")
            return

        template, template_err = load_prompt_template("buyer_requirements_prompt.txt")
        if template_err or template is None:
            st.error(template_err or "Failed to load buyer requirements prompt.")
            return

        available_localities = sorted(df["locality"].unique().tolist())
        prompt_text = template.format(
            available_localities=", ".join(available_localities),
            buyer_query=buyer_query.strip(),
        )

        with st.spinner("Extracting your requirements with AI..."):
            raw_ai_output, api_err = call_groq_llm(prompt_text, temperature=0.0, max_tokens=2048)

        if api_err or raw_ai_output is None:
            st.error(api_err or "Could not get a response from the AI service.")
            return

        extracted, val_err = parse_buyer_requirements(raw_ai_output, available_localities)
        if val_err or extracted is None:
            st.error(val_err or "Extracted filters could not be validated.")
            return

        st.session_state["last_extracted_filters"] = extracted

    if "last_extracted_filters" in st.session_state:
        extracted = st.session_state["last_extracted_filters"]
        st.markdown("#### Extracted Buyer Requirements")
        render_extracted_requirements(extracted)

        matches_df = filter_properties(
            df,
            locality=extracted.get("locality"),
            bhk=extracted.get("bhk"),
            max_budget_lakhs=extracted.get("max_budget_lakhs"),
            furnishing=extracted.get("furnishing"),
            required_amenities=extracted.get("required_amenities"),
        )

        st.markdown(f"#### Matching Properties ({len(matches_df)} found)")
        if matches_df.empty:
            st.warning(
                "No properties matched all of your extracted requirements. "
                "Try increasing your budget, broadening the locality, or removing an amenity filter."
            )
        else:
            render_property_cards(matches_df, columns_per_row=2)


def render_ai_description_generator(df: pd.DataFrame) -> None:
    st.subheader("✍️ AI Listing Description Generator")
    st.write(
        "Explore detailed, AI-generated property descriptions highlighting key features, specifications, pricing and available amenities of each listing."
    )

    listing_options = df["listing_id"].tolist()
    labels = {
        row["listing_id"]: f"{row['listing_id']} — {row['bhk']} BHK in {row['locality']} (₹ {row['price_lakhs']:.1f} L)"
        for _, row in df.iterrows()
    }

    selected_id = st.selectbox(
        "Select Property Listing",
        options=listing_options,
        format_func=lambda lid: labels.get(lid, lid),
    )

    row = df.loc[df["listing_id"] == selected_id].iloc[0]
    amenities_list = parse_amenities(row["amenities"])
    amenities_display = ", ".join(amenities_list) if amenities_list else "None"

    with st.container(border=True):
        st.markdown("**Verified Listing Facts (Source of Truth)**")
        f1, f2, f3, f4 = st.columns(4)
        f1.metric("Configuration", f"{int(row['bhk'])} BHK")
        f2.metric("Built-up Area", f"{int(row['area_sqft']):,} sq ft")
        f3.metric("Price", f"₹ {float(row['price_lakhs']):.1f} Lakhs")
        f4.metric("Furnishing", str(row["furnishing"]))
        st.markdown(
            f"**Locality:** {row['locality']} &nbsp;|&nbsp; "
            f"**Price/sq ft:** ₹ {float(row['price_per_sqft']):,.2f} &nbsp;|&nbsp; "
            f"**Listed Amenities:** {amenities_display}"
        )

    if st.button("Generate Fact-Checked Description", type="primary"):
        template, template_err = load_prompt_template("listing_description_prompt.txt")
        if template_err or template is None:
            st.error(template_err or "Failed to load listing description prompt.")
            return

        base_prompt = template.format(
            listing_id=row["listing_id"],
            locality=row["locality"],
            bhk=int(row["bhk"]),
            area_sqft=int(row["area_sqft"]),
            price_lakhs=float(row["price_lakhs"]),
            price_per_sqft=f"{float(row['price_per_sqft']):,.2f}",
            furnishing=row["furnishing"],
            amenities=amenities_display,
        )

        all_localities = df["locality"].unique().tolist()
        max_attempts = 2
        prompt_to_send = base_prompt
        final_description: str | None = None
        last_issues: list[str] = []

        with st.spinner("Generating and fact-checking description with AI..."):
            for _ in range(max_attempts):
                generated, api_err = call_groq_llm(prompt_to_send, temperature=0.3, max_tokens=2048)
                if api_err or generated is None:
                    st.error(api_err or "Could not generate listing description.")
                    return

                is_valid, issues = validate_listing_description(generated, row, all_localities)
                if is_valid:
                    final_description = generated
                    break

                last_issues = issues
                correction_note = (
                    "\n\nIMPORTANT CORRECTION: Your previous draft failed validation for these reasons: "
                    + "; ".join(issues)
                    + " Rewrite the ~70-word description strictly using ONLY the verified property details above."
                )
                prompt_to_send = base_prompt + correction_note

        if final_description is None:
            st.error(
                "Generated description was rejected by the fact-check validator because it included "
                "unsupported details:\n- " + "\n- ".join(last_issues)
            )
            return

        st.session_state["generated_description"] = {
            "listing_id": selected_id,
            "text": final_description,
            "word_count": len(final_description.split()),
        }

    saved = st.session_state.get("generated_description")
    if saved and saved.get("listing_id") == selected_id:
        st.success(f"Fact-check passed! Word count: {saved['word_count']} words.")
        st.markdown("#### Generated Property Description")
        render_copyable_description_card(saved["text"], str(selected_id))


def render_locality_price_comparison(df: pd.DataFrame) -> None:
    st.subheader("📈 Locality Price Comparison")
    st.write(
        "Compare any property's price per sq ft against the average for its locality. "
        "All pricing figures are calculated from the listings, and AI explains the result without price predictions."
    )

    listing_options = df["listing_id"].tolist()
    labels = {
        row["listing_id"]: f"{row['listing_id']} — {row['locality']} ({row['bhk']} BHK, ₹ {row['price_lakhs']:.1f} L)"
        for _, row in df.iterrows()
    }

    selected_id = st.selectbox(
        "Select Property to Compare",
        options=listing_options,
        format_func=lambda lid: labels.get(lid, lid),
        key="comparison_select_id",
    )

    comp = compute_locality_comparison(df, selected_id)

    m1, m2, m3 = st.columns(3)
    m1.metric("Property Price / sq ft", f"₹ {comp['property_price_per_sqft']:,.2f}")
    m2.metric(
        f"{comp['locality']} Average / sq ft",
        f"₹ {comp['locality_avg_price_per_sqft']:,.2f}",
        help=f"Calculated across {comp['locality_listing_count']} listings in {comp['locality']}.",
    )
    delta_prefix = "+" if comp["sqft_diff"] > 0 else ""
    m3.metric(
        "Comparison Status",
        f"{comp['comparison_status']} Average",
        delta=f"{delta_prefix}{comp['percentage_diff']:.2f}% ({delta_prefix}₹ {comp['sqft_diff']:,.2f}/sq ft)",
        delta_color="inverse",
    )

    comp_chart_df = pd.DataFrame(
        {
            "Category": [f"Selected ({comp['listing_id']})", f"{comp['locality']} Average"],
            "Price per sq ft (INR)": [comp["property_price_per_sqft"], comp["locality_avg_price_per_sqft"]],
        }
    )
    comp_chart = (
        alt.Chart(comp_chart_df)
        .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, width=70)
        .encode(
            x=alt.X("Category:N", title=""),
            y=alt.Y("Price per sq ft (INR):Q", title="Price per sq ft (₹)"),
            color=alt.Color(
                "Category:N",
                scale=alt.Scale(range=["#1B3B6F", "#627D98"]),
                legend=None,
            ),
            tooltip=["Category", "Price per sq ft (INR)"],
        )
        .properties(height=280)
    )
    st.altair_chart(comp_chart, width="stretch")

    if st.button("Explain Price Comparison with AI", type="primary"):
        template, template_err = load_prompt_template("price_comparison_prompt.txt")
        if template_err or template is None:
            st.error(template_err or "Failed to load price comparison prompt.")
            return

        prompt_text = template.format(**comp)
        with st.spinner("Generating plain-language explanation with AI..."):
            explanation, api_err = call_groq_llm(prompt_text, temperature=0.2, max_tokens=2048)

        if api_err or explanation is None:
            st.error(api_err or "Could not generate explanation.")
            return

        is_valid, issues = validate_comparison_explanation(explanation)
        if not is_valid:
            st.error("AI explanation rejected due to Responsible AI policy: " + "; ".join(issues))
            return

        st.session_state["comparison_explanation"] = {
            "listing_id": selected_id,
            "text": explanation,
        }

    saved_exp = st.session_state.get("comparison_explanation")
    if saved_exp and saved_exp.get("listing_id") == selected_id:
        st.info(saved_exp["text"])


def render_property_search_and_filters(df: pd.DataFrame) -> None:
    st.subheader("🔎 Property Search & Filtering")
    st.write("Filter properties across locality, BHK, budget, furnishing, and amenities.")

    localities = ["All"] + sorted(df["locality"].unique().tolist())
    bhk_options = ["All", 1, 2, 3, 4]
    furnishing_options = ["All", "Unfurnished", "Semi", "Full"]
    all_amenities = get_unique_amenities(df)

    min_price = float(df["price_lakhs"].min())
    max_price = float(df["price_lakhs"].max())

    col1, col2, col3, col4 = st.columns(4)
    selected_locality = col1.selectbox("Locality", options=localities)
    selected_bhk = col2.selectbox("BHK", options=bhk_options)
    selected_furnishing = col3.selectbox("Furnishing", options=furnishing_options)
    selected_max_budget = col4.number_input(
        "Max Budget (₹ Lakhs)",
        min_value=1.0,
        max_value=max(max_price + 100.0, 1000.0),
        value=max_price,
        step=5.0,
        help=f"Dataset price range: ₹ {min_price:.1f} L – ₹ {max_price:.1f} L",
    )

    selected_amenities = st.multiselect(
        "Required Amenities (must include all selected)",
        options=all_amenities,
    )

    filtered_df = filter_properties(
        df,
        locality=None if selected_locality == "All" else selected_locality,
        bhk=None if selected_bhk == "All" else int(selected_bhk),
        max_budget_lakhs=selected_max_budget,
        furnishing=None if selected_furnishing == "All" else selected_furnishing,
        required_amenities=selected_amenities,
    )

    st.markdown(f"**Showing {len(filtered_df)} of {len(df)} properties**")

    if filtered_df.empty:
        st.warning("No properties match the selected filter criteria. Try relaxing one or more filters.")
        return

    view_mode = st.radio("Display Format", ["Table View", "Property Cards"], horizontal=True)
    if view_mode == "Table View":
        display_df = filtered_df[
            [
                "listing_id",
                "locality",
                "bhk",
                "area_sqft",
                "price_lakhs",
                "price_per_sqft",
                "furnishing",
                "amenities",
            ]
        ].rename(
            columns={
                "listing_id": "Listing ID",
                "locality": "Locality",
                "bhk": "BHK",
                "area_sqft": "Area (sq ft)",
                "price_lakhs": "Price (₹ Lakhs)",
                "price_per_sqft": "Price / sq ft (₹)",
                "furnishing": "Furnishing",
                "amenities": "Amenities",
            }
        )
        st.dataframe(display_df, width="stretch", hide_index=True)
    else:
        render_property_cards(filtered_df, columns_per_row=2)


def main() -> None:
    st.set_page_config(
        page_title="Real Estate Listing Assistant",
        page_icon="🏠",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_custom_theme()

    if "active_df" not in st.session_state:
        sample_df, sample_err = load_and_validate_csv(SAMPLE_CSV_PATH)
        if sample_err or sample_df is None:
            st.error(f"Startup Error: {sample_err}")
            st.stop()
        st.session_state["active_df"] = sample_df
        st.session_state["dataset_label"] = "Sample Dataset (data/property_listings.csv)"

    df: pd.DataFrame = st.session_state["active_df"]

    st.sidebar.markdown("## 🏠 Listing Assistant")
    st.sidebar.markdown("---")

    pages = {
        "📊 Dashboard": render_dashboard,
        "📂 CSV Upload & Data Preview": render_csv_upload_and_preview,
        "🤖 AI Buyer Search": render_ai_buyer_search,
        "✍️ AI Listing Description": render_ai_description_generator,
        "📈 Locality Price Comparison": render_locality_price_comparison,
        "🔎 Property Search & Filters": render_property_search_and_filters,
    }

    nav_section = st.sidebar.radio("Navigation", options=list(pages.keys()))

    st.sidebar.markdown("---")
    st.sidebar.markdown("**Dataset Status**")
    st.sidebar.caption(st.session_state.get("dataset_label", "Sample Dataset"))
    st.sidebar.caption(f"Listings: {len(df)} | Localities: {df['locality'].nunique()}")

    st.markdown(
        """
        <div class="hero-banner">
            <h1>Real Estate Listing Assistant</h1>
            <p>AI-powered property discovery, fact-checked listing descriptions, and locality price insights.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    pages[nav_section](df)


if __name__ == "__main__":
    main()
