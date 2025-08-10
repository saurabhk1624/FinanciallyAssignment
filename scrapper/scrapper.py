import re
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright
from database import get_db_connection, execute_query
from queries import  CREATE_DROPDOWN_TABLE,CREATE_MANUFACTURE_DATA_TABLE, CREATE_VEHICLE_DATA_TABLE,DELETE_ALL_VEHICLE_DATA,DELETE_ALL_MANUFACTURE_DATA

def scrape_and_store_data():
    """Main function to scrape data and store in database"""
    # Clear existing data
    execute_query(DELETE_ALL_VEHICLE_DATA)
    execute_query(DELETE_ALL_MANUFACTURE_DATA)
    
    
    # Scrape vehicle type data
    vehicle_data = scrape_vehicle_data()
    store_data(vehicle_data, "Vehicle Type")
    
    # Scrape manufacturer data
    manufacturer_data = scrape_manufacturer_data()
    store_data(manufacturer_data, "Manufacturer")

def scrape_vehicle_data():
    """Scrape vehicle type-wise registration data"""
    print("Starting vehicle type data scraping...")
    all_data = []
    
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        # Navigate to Vahan dashboard
        page.goto("https://vahan.parivahan.gov.in/vahan4dashboard/vahan/view/reportview.xhtml")
        time.sleep(5)
        
        for year in ["2023", "2024"]:
            print(f"\n--- Year: {year} ---")

            # Select year
            page.locator("#selectedYear span").click()
            page.get_by_role("option", name=year).click()

            # Select "Month Wise"
            page.locator("#xaxisVar span").click()
            page.get_by_role("option", name="Month Wise").click()

            # Click Refresh
            page.get_by_role("button", name="Refresh").click()
            page.wait_for_selector("#groupingTable_data tr")
            time.sleep(4)


            # Loop through all pages for this year
            while True:
                page_data = extract_table_data(page, year)
                all_data.extend(page_data)
                
                # Check if "Next" button is disabled
                next_button = page.locator(".ui-paginator-next")
                if "ui-state-disabled" in next_button.get_attribute("class"):
                    break  # no more pages

                # Go to next page
                next_button.click()
                page.wait_for_selector("#groupingTable_data tr")
                time.sleep(1)  # slight delay for content load

        context.close()
        browser.close()
    
    print(f"Scraped {len(all_data)} vehicle type records")
    return all_data

def extract_table_data(page,year):
    rows = page.query_selector_all("#groupingTable_data tr")
    for row in rows:
        cells = row.query_selector_all("td")
        row_data = [cell.inner_text().strip() for cell in cells]
        if any(row_data):
            print(row_data)

    # Check if "Next" button is disabled
    
    # Go to next page
  

if __name__ == "__main__":
    scrape_and_store_data()