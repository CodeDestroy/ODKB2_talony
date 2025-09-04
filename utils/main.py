import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException

from config import (
    URL, USERNAME, PASSWORD,
    DATE_START, DATE_END, DEPARTMENT_NAME,
    MAX_CLAIMS, SHORT_SLEEP, MID_SLEEP, LONG_SLEEP
)

def start_driver():
    logging.info("Запуск Chrome...")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    wait = WebDriverWait(driver, 15)
    return service, driver, wait

def wait_for_table_data(driver, col_name, timeout=60):
    end_time = time.time() + timeout
    while time.time() < end_time:
        tables = driver.find_elements(By.TAG_NAME, "table")
        if len(tables) < 2:
            time.sleep(0.5)
            continue

        data_table = tables[1]

        # Прокрутка для подгрузки ленивых данных
        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", data_table)
        time.sleep(1)

        rows = data_table.find_elements(By.CSS_SELECTOR, "tbody tr")
        data_loaded = False
        for r in rows:
            cells = r.find_elements(By.TAG_NAME, "td")
            for cell in cells:
                cell_text = driver.execute_script("return arguments[0].innerText.trim();", cell)
                if cell_text and "Данные не найдены" not in cell_text:
                    data_loaded = True
                    break
            if data_loaded:
                break

        if data_loaded:
            return 57
        time.sleep(0.5)

    raise Exception(f"Не найдена колонка '{col_name}' или данные таблицы не загрузились")


def get_next_unprocessed_row(driver, processed_claims, timeout=60):
    tables = driver.find_elements(By.TAG_NAME, "table")
    if len(tables) < 2:
        return None, None

    data_table = tables[1]
    end_time = time.time() + timeout
    last_count = 0

    while time.time() < end_time:
        rows = data_table.find_elements(By.CSS_SELECTOR, "tbody tr")
        for r in rows:
            cells = r.find_elements(By.TAG_NAME, "td")
            claim_id = cells[0].text.strip()
            if claim_id not in processed_claims:
                return r, claim_id

        current_count = len(rows)
        if current_count > last_count:
            last_count = current_count
        else:
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", data_table)
            time.sleep(0.5)

    return None, None

def login(wait, driver):
    wait.until(EC.presence_of_element_located((By.NAME, "login"))).send_keys(USERNAME)
    driver.find_element(By.NAME, "password").send_keys(PASSWORD + Keys.ENTER)


def findInputOnMainPage(wait, label):
    input = wait.until(EC.presence_of_element_located(
        (By.XPATH, f"//label[contains(text(),'{label}')]/following::input[1]")
    ))
    return input

def setInputValue(input, value):
    input.send_keys(value)

def findSelect(wait, label):
    labelFinded = wait.until(EC.presence_of_element_located(
        (By.XPATH, f"//label[contains(text(), {label})]")
    ))
    select = labelFinded.find_element(By.XPATH, "./following-sibling::div//div[contains(@class,'Select-control')]")
    return select

def checkSelectValue(driver, select):
    value = driver.execute_script("""
        const container = arguments[0];
        const selected = container.querySelector('.Selected-item');
        return selected ? selected.innerText.trim() : '';
    """, select)
    return value

def setSelectValue(driver, select, newValue):
    driver.execute_script("arguments[0].scrollIntoView(true);", select)
    select.click()
    time.sleep(0.3)
    dep_input = select.find_element(By.TAG_NAME, "input")
    dep_input.send_keys(newValue)
    time.sleep(0.3)
    dep_input.send_keys(Keys.ENTER)
    logging.info(f"Поле заполнено новым значением: {newValue}")
