import re
import time
import pandas as pd
from dropdown import YearEnum, get_or_create_dropdown_id,get_dropdown_id_if_exists
import numpy as np
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright
from database import get_db_connection, execute_query
from queries import DELETE_ALL_VEHICLE_DATA,DELETE_ALL_MANUFACTURE_DATA,INSERT_MANUFACTURE_DATA,INSERT_VEHICLE_DATA
import calendar
import threading

def month_num_to_name(month_num: int) -> str:
    """Convert month number (1-12) to full month name."""
    if 1 <= month_num <= 12:
        return calendar.month_name[month_num]
def scrape_and_store_data():
    """Main function to scrape data and store in database"""
    # Clear existing data
    execute_query(DELETE_ALL_VEHICLE_DATA)
    execute_query(DELETE_ALL_MANUFACTURE_DATA)
    
    
    # Scrape vehicle type data
    vehicle_data = scrape_vehicle_data()
    store_vehicle_data(vehicle_data)
    
    # Scrape manufacturer data
    manufacturer_data = get_manufacture_data()
    # store_manufacturer_data(manufacturer_data)

def scrape_vehicle_data():
    """Scrape vehicle type-wise registration data"""
    print("Starting vehicle type data scraping...")
    all_data = []
    execute_query(DELETE_ALL_VEHICLE_DATA)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        page.goto("https://vahan.parivahan.gov.in/vahan4dashboard/vahan/view/reportview.xhtml")
        time.sleep(5)
        
        for year in ["2024", "2025"]:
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
                page_data = extract_vehicle_table_data(page, year)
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

def get_manufacture_data():
    all_data = []
    execute_query(DELETE_ALL_MANUFACTURE_DATA)
    def scrape_year(year):
        nonlocal all_data
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()
            page.goto("https://vahan.parivahan.gov.in/vahan4dashboard/vahan/view/reportview.xhtml", timeout=60000)
            time.sleep(5)
            page.wait_for_selector("#selectedYear span", timeout=20000)

            print(f"\n--- Year: {year} ---")

            # Select year
            page.locator("#selectedYear span").click()
            page.get_by_role("option", name=year).click()

            ## Select Maker 
            page.locator("#yaxisVar span").click()
            page.get_by_role("option", name="Maker").click()
            time.sleep(2)
            page.locator("#xaxisVar span").click()
            page.get_by_role("option", name="Month Wise").click()

            # Click Refresh
            page.get_by_role("button", name="Refresh").click()
            time.sleep(4)
            page.wait_for_selector("#groupingTable_data tr")

            # Loop through all pages for this year
            while True:
                page_data = extract_manufacture_table_data(page, year)
                if page_data:
                    # Instead of returning, you can store directly in DB
                    store_manufacturer_data(page_data)
                    all_data.extend(page_data)

                # Check if "Next" button is disabled
                next_button = page.locator(".ui-paginator-next")
                if "ui-state-disabled" in next_button.get_attribute("class"):
                    break  # no more pages

                # Go to next page
                next_button.click()
                page.wait_for_selector("#groupingTable_data tr")
                time.sleep(1)

            context.close()
            browser.close()

    # Create threads for each year
    years = ["2024", "2025"]
    threads = [threading.Thread(target=scrape_year, args=(year,)) for year in years]

    # Start threads
    for t in threads:
        t.start()

    # Wait for all to finish
    for t in threads:
        t.join()

    print(f"Scraped {len(all_data)} vehicle type records")
    return all_data

def extract_manufacture_table_data(page,year):
    page_data = []
    rows = page.query_selector_all("#groupingTable_data tr")
    for row in rows:
        cells = row.query_selector_all("td")
        row_data = [cell.inner_text().strip() for cell in cells]
        if any(row_data):
            print(row_data)
            row_data = row_data[1:-1]
            manufacturer = row_data[0]
            year_id = YearEnum.from_year(int(year)).value
            for i in range(1, len(row_data)):
                manufacturer_id = get_or_create_dropdown_id(manufacturer, "MANUFACTURER")
                registrations = parse_number(row_data[i])
                page_data.append({
                    "manufacturer": manufacturer_id,
                    "month": i,
                    "year": year_id,
                    "count": registrations
                })
    
    return page_data

def extract_vehicle_table_data(page,year):
    page_data = []
    rows = page.query_selector_all("#groupingTable_data tr")
    for row in rows:
        cells = row.query_selector_all("td")
        row_data = [cell.inner_text().strip() for cell in cells]
        if any(row_data):
            row_data = row_data[1:-1]
            vehicle_class = row_data[0]
            year_id = YearEnum.from_year(int(year)).value
            for i in range(1, len(row_data)):
                class_id = get_dropdown_id_if_exists(vehicle_class)
                if class_id is None:
                    continue
                registrations = parse_number(row_data[i])
                page_data.append({
                    "vehicle_class": class_id,
                    "month": i,
                    "year": year_id,
                    "count": registrations
                })
    
    return page_data

def store_manufacturer_data(data):
    """Store manufacturer data in database"""
    if not data:
        print("No manufacturer data to store")
        return
    
    # Prepare data for insertion
    records = [
        (
            item['manufacturer'],
            item['month'],
            item['year'],
            item['count']
        )
        for item in data
    ]
    
    # Store in database
    execute_query(INSERT_MANUFACTURE_DATA, params=records, many=True)
    print(f"Stored {len(records)} manufacturer records in database")


def store_vehicle_data(data):
    """Store vehicle data in database"""
    if not data:
        print("No vehicle data to store")
        return
    
    # Prepare data for insertion
    records = [
        (
            item['vehicle_class'],
            item['month'],
            item['year'],
            item['count']
        )
        for item in data
    ]
    
    # Store in database
    execute_query(INSERT_VEHICLE_DATA, params=records, many=True)
    print(f"Stored {len(records)} vehicle records in database")
   


def parse_number(value: str) -> int:
    value=value.strip().replace(",", "")
    return int(value)

if __name__ == "__main__":
    scrape_and_store_data()