import io
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import time
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
from selenium.common.exceptions import TimeoutException

def select_chosen_dropdown(driver, wait, container_id, option_text):
    """
    A custom helper function to safely open and select an option from JoSAA's custom dropdowns.
    """
    # 1. Wait for the box to be clickable and click it
    box = wait.until(EC.element_to_be_clickable((By.ID, container_id)))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", box)
    time.sleep(0.5)
    box.click()
    
    # 2. Wait for the specific text option to become fully visible inside the open box
    option_xpath = f"//div[@id='{container_id}']//li[text()='{option_text}']"
    option = wait.until(EC.visibility_of_element_located((By.XPATH, option_xpath)))
    
    # 3. Click it safely
    option.click()

#so that the chrome window stays open after performing operations
chrome_options = Options()
chrome_options.add_experimental_option("detach", True)
#open browser
driver = webdriver.Chrome(options = chrome_options)
driver.get("https://josaa.nic.in/or-cr/")
wait = WebDriverWait(driver,10)

#find and click the link to open new tab containing the dropdown menu
gateway_link = wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Previous Years Opening and Closing Ranks")))
gateway_link.click()
print("Gateway link clicked, waiting for popup")

wait.until(EC.alert_is_present())
alert_popup = driver.switch_to.alert
alert_popup.accept()
print("Popup accepted successfully!")
wait.until(EC.number_of_windows_to_be(2))

#store list of all open tabs and then switch to tab at index 1.
all_tabs = driver.window_handles
driver.switch_to.window(all_tabs[1])
print("Successfully switched to the new tab, ready for dropdowns.")
time.sleep(3)

years = ["2025","2024","2023"]
rounds = ["1","2","3","4","5","6"]

for year in years:
    for rnd in rounds:
        # --- 1. DYNAMICALLY SELECT THE YEAR ---
        select_chosen_dropdown(driver, wait, "ctl00_ContentPlaceHolder1_ddlYear_chosen", year)
        print(f"Selected Year: {year}")
        time.sleep(3) # Wait for Round data to load from server

        # --- 2. DYNAMICALLY SELECT THE ROUND ---
        try:
            select_chosen_dropdown(driver, wait, "ctl00_ContentPlaceHolder1_ddlroundno_chosen", rnd)
            print(f"Selected Round: {rnd}")
        except TimeoutException:
            print(f"--> Notice: Round {rnd} does not exist for the year {year}. Skipping...")
            continue
        time.sleep(2) # Wait for Institute Types to stabilize

        # --- 3. SET REMAINING MENUS TO "ALL" ---
        select_chosen_dropdown(driver, wait, "ctl00_ContentPlaceHolder1_ddlInstype_chosen", "ALL")
        print("Inst. type selected: ALL")
        time.sleep(2) 

        select_chosen_dropdown(driver, wait, "ctl00_ContentPlaceHolder1_ddlInstitute_chosen", "ALL")
        print("Inst. name selected: ALL")
        time.sleep(2) 

        select_chosen_dropdown(driver, wait, "ctl00_ContentPlaceHolder1_ddlBranch_chosen", "ALL")
        print("Academic Program selected: ALL")
        time.sleep(2) 

        select_chosen_dropdown(driver, wait, "ctl00_ContentPlaceHolder1_ddlSeatType_chosen", "ALL")
        print("Seat Type selected: ALL")
        time.sleep(1)

        #submit and download data as csv files
        submit_btn = driver.find_element(By.ID, "ctl00_ContentPlaceHolder1_btnSubmit")
        submit_btn.click()
        print("Submit button pressed. Rendering master table...")
        time.sleep(6)
        raw_html = driver.page_source
        all_tables = pd.read_html(io.StringIO(raw_html))
        
        #making sure data exists before downloading
        if len(all_tables) > 0:
            josaa_dataset = all_tables[0]
            filename = f"josaa_{year}_round_{rnd.split()[-1]}.csv"
            josaa_dataset.to_csv(filename, index=False)
            print(f"Success! Saved data collection package to: {filename}")
        else:
            print(f"Warning: No data table could be fetched for {year} {rnd}")