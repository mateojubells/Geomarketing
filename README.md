# 🏠 Ojeador Local

**Geospatial competition analysis for businesses in Spain**

A tool that uses INE (Spanish National Statistics Institute) data and PostGIS to analyze commercial areas and calculate competitive saturation indexes.

---

## ✨ Features

- 🗺️ **Geospatial Analysis**: PostGIS queries across all Spain
- 📊 **INE Data**: 36,000+ mapped census sections
- 🏪 **Google Places Integration**: Real-time competitor analysis
- 🤖 **Generative AI**: Analysis with LLM (GitHub Models)
- 📈 **Interactive Dashboard**: Streamlit + Folium
- ☁️ **Cloud Ready**: Supabase + PostgreSQL

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Supabase account (free at https://supabase.com)
- API Keys:
  - Google Maps (Places API)
  - GitHub Token (for GitHub Models)

### 1. Supabase Setup

Follow the complete guide: [SUPABASE_SETUP.md](docs/SUPABASE_SETUP.md)

**Quick summary:**
1. Upload the `ine_secciones` table to Supabase (see `test.py` in the root)
2. Copy credentials from the dashboard

### 2. Configure Environment Variables

```bash
# Copy the template
cp .env.example .env

# Edit .env with your values
# SUPABASE_URL, SUPABASE_KEY, DATABASE_URL, GOOGLE_MAPS_API_KEY, GITHUB_TOKEN
