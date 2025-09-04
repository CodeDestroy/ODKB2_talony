import time
import logging
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC

from config import EXPLICIT_WAIT, SHORT_SLEEP, MID_SLEEP


def init_driver():
    """
    Создаёт новый экземпляр Chrome + WebDriverWait.
    Каждый перезапуск создаёт 'свежий' браузер.
    """
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    wait = WebDriverWait(driver, EXPLICIT_WAIT)
    return driver, wait


def wait_for_table_data(driver, timeout=60):
    """
    Ждём, пока в таблице появятся любые непустые строки (не 'Данные не найдены').
    Возвращает True при успехе, иначе кидает Exception.
    """
    end_time = time.time() + timeout
    while time.time() < end_time:
        tables = driver.find_elements(By.TAG_NAME, "table")
        if len(tables) < 2:
            time.sleep(0.5)
            continue

        data_table = tables[1]

        # Прокрутка для ленивой подгрузки
        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", data_table)
        time.sleep(1)

        rows = data_table.find_elements(By.CSS_SELECTOR, "tbody tr")
        for r in rows:
            cells = r.find_elements(By.TAG_NAME, "td")
            for cell in cells:
                cell_text = driver.execute_script("return arguments[0].innerText.trim();", cell)
                if cell_text and "Данные не найдены" not in cell_text:
                    return True
        time.sleep(0.5)

    raise Exception("Данные таблицы не загрузились за отведённое время")


def wait_for_claim_loaded(driver, timeout=60):
    """
    Ждём появления карточки: ищем первый div с классами 'jss12 jss45',
    внутри которого есть текст 'WEB-ОМС'. Возвращаем найденный div.
    """
    wait = WebDriverWait(driver, timeout)

    def check_loaded(d):
        divs = d.find_elements(By.XPATH, "//div[contains(@class,'jss12') and contains(@class,'jss45')]")
        if not divs:
            return False
        if "WEB-ОМС" in divs[0].text:
            return divs[0]
        return False

    try:
        return wait.until(check_loaded)
    except TimeoutException:
        raise TimeoutException("Карточка не загрузилась за отведённое время")


def get_next_unprocessed_row(driver, processed_claims, timeout=60, claim_id_col_index=1):
    """
    Возвращает (webelement строки, claim_id) для первой не обработанной записи.
    Скроллит вниз для подгрузки. claim_id читаем из столбца claim_id_col_index (по твоему коду — 1).
    """
    tables = driver.find_elements(By.TAG_NAME, "table")
    if len(tables) < 2:
        return None, None

    data_table = tables[1]
    end_time = time.time() + timeout
    last_count = 0

    while time.time() < end_time:
        rows = data_table.find_elements(By.CSS_SELECTOR, "tbody tr")

        # Ищем первую непросмотренную строку
        for r in rows:
            cells = r.find_elements(By.TAG_NAME, "td")
            if not cells or len(cells) <= claim_id_col_index:
                continue
            claim_id = cells[claim_id_col_index].text.strip()
            if claim_id and claim_id not in processed_claims:
                return r, claim_id

        # Если новых строк не появилось — скроллим для подгрузки
        current_count = len(rows)
        if current_count > last_count:
            last_count = current_count
        else:
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", data_table)
            time.sleep(0.5)

    return None, None


def click_search_again(wait):
    btn = wait.until(EC.element_to_be_clickable(
        (By.XPATH, "//button[.//span[contains(text(),'Поиск')]]")
    ))
    btn.click()
    time.sleep(1)
    logging.info("Нажали 'Поиск' для обновления результатов")
