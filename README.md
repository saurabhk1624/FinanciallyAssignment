# Project Setup Guide

## Prerequisites
- Git
- Docker (see installation instructions below if needed)

## Getting Started

### 1. Clone the repository
```bash
git clone git@github.com:saurabhk1624/FinanciallyAssignment.git

```
### 2. Navigate to the Project Directory
```bash
cd FinanciallyAssignment/docker
```
### 3. Install Docker
``` bash
If you don’t have Docker installed, follow the instructions here:
👉 Install Docker
```
### 4. Build and Run the Containers
```bash
docker compose up --build -d
```
### 5. Access the Application
```bash
Open your browser and go to:
👉 http://localhost:8501
```


# Documentation for Scrapper

### 1. Running Scrapper from UI

```bash
The dashboard includes built-in scrapers accessible from the sidebar:
Scrape Vehicle Data → Fetches latest vehicle data.
Scrape Manufacture Data → Fetches manufacturer details.
```

### 2. Running both Scrapper through python shell 

```bash
docker exec -it financially_free bash
python
from scrapper import scrape_and_store_data
scrape_and_store_data()
```


