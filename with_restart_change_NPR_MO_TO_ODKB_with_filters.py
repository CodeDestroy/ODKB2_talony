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

# ================= ЛОГИРОВАНИЕ =================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)

# ================= НАСТРОЙКИ =================
URL = "http://10.36.0.142:9000/"
USERNAME = "admin_odkb2"
PASSWORD = "7y6HJnb"

DATE_START = "01-06-25"
DATE_END = "30-06-25"

ORG_NAME = '360010 БУЗ ВО "ОДКБ №2"'
DEPARTMENT_NAME = "00383100111012001"


# ================= ФУНКЦИИ =================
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


def wait_for_claim_loaded(driver, timeout=60):
    wait = WebDriverWait(driver, timeout)
    try:
        def check_loaded(d):
            divs = d.find_elements(By.XPATH, "//div[contains(@class,'jss12') and contains(@class,'jss45')]")
            if not divs:
                return False
            if "WEB-ОМС" in divs[0].text:
                return divs[0]
            return False

        loaded_div = wait.until(check_loaded)
        return loaded_div
    except TimeoutException:
        raise TimeoutException("Карточка не загрузилась за отведённое время")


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


# ================= ОСНОВНОЙ СКРИПТ =================
def run_script():

    """ main.py start_driver """
    logging.info("Запуск Chrome...")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    wait = WebDriverWait(driver, 15)

    """ --- """

    try:
        # ================= 1. АВТОРИЗАЦИЯ =================
        logging.info("Открываю сайт и выполняю авторизацию...")
        driver.get(URL)

        """ main.py login """
        wait.until(EC.presence_of_element_located((By.NAME, "login"))).send_keys(USERNAME)
        driver.find_element(By.NAME, "password").send_keys(PASSWORD + Keys.ENTER)
        """ --- """
        time.sleep(5)

        # ================= 2. УСТАНОВКА ФИЛЬТРОВ =================
        logging.info("Устанавливаю фильтры поиска...")
        time.sleep(10)

        """ main  findInputOnMainPage"""

        start_input = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//label[contains(text(),'Начало')]/following::input[1]")
        ))
        end_input = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//label[contains(text(),'Окончание')]/following::input[1]")
        ))

        """  """
        start_input.clear()

        """ main setInputValue """
        start_input.send_keys(DATE_START)
        end_input.clear()
        end_input.send_keys(DATE_END)

        toggles = wait.until(EC.presence_of_all_elements_located(
            (By.XPATH, "//div[contains(@class,'jss153') and contains(@class,'jss362')]")
        ))
        for toggle in toggles[:2]:
            toggle.click()
            time.sleep(0.3)


        label = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//label[contains(text(), 'Подразделение:')]")
        ))
        select_control = label.find_element(By.XPATH, "./following-sibling::div//div[contains(@class,'Select-control')]")
        select_control.click()
        dep_input = select_control.find_element(By.TAG_NAME, "input")
        dep_input.send_keys(DEPARTMENT_NAME)
        time.sleep(0.5)
        dep_input.send_keys(Keys.ENTER)

        search_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[.//span[contains(text(),'Поиск')]]")))
        search_btn.click()

        time.sleep(60)

        # ================= 3. ОБРАБОТКА ТАЛОНОВ =================
        processed_claims = set()
        claim_counter = 0

        while True:
            if (len(processed_claims) > 2450):
                logging.info("✅ Все доступные талоны обработаны — работа завершена")
                break

            tables = driver.find_elements(By.TAG_NAME, "table")
            if len(tables) < 2:
                logging.info("Таблица с данными не найдена, ждем...")
                time.sleep(1)
                continue

            data_table = tables[1]
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", data_table)
            time.sleep(1)

            rows = data_table.find_elements(By.CSS_SELECTOR, "tbody tr")
            target_row = None
            claim_id = None

            for r in rows:
                cells = r.find_elements(By.TAG_NAME, "td")
                if not cells:
                    continue
                claim_id = cells[1].text.strip()
                if claim_id not in processed_claims:
                    target_row = r
                    break
            time.sleep(5)

            if not target_row:
                search_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[.//span[contains(text(),'Поиск')]]")))
                search_btn.click()
                time.sleep(15)
                logging.info("✅ Все доступные талоны обработаны — обновляем страницу")
                continue

            processed_claims.add(claim_id)
            claim_counter += 1
            logging.info(f"Обрабатываю талон №{claim_counter} (ID: {claim_id})...")

            actions = ActionChains(driver)
            actions.double_click(target_row).perform()

            loaded_div = wait_for_claim_loaded(driver, timeout=60)
            logging.info(f"Талон {claim_id} загружен, текст: {loaded_div.text[:50]}")

            driver.find_element(By.ID, "reference-number").send_keys('-' + Keys.TAB)

            label = wait.until(EC.presence_of_element_located(
                (By.XPATH, "//label[contains(text(), 'Организация (направившая):')]")
            ))
            select_control = label.find_element(By.XPATH, "./following-sibling::div//div[contains(@class,'Select-control')]")

            existing_value = driver.execute_script("""
                const container = arguments[0];
                const selected = container.querySelector('.Selected-item');
                return selected ? selected.innerText.trim() : '';
            """, select_control)

            if existing_value:
                logging.info(f"Поле МО уже заполнено: {existing_value}")
            else:
                driver.execute_script("arguments[0].scrollIntoView(true);", select_control)
                select_control.click()
                time.sleep(0.3)
                dep_input = select_control.find_element(By.TAG_NAME, "input")
                dep_input.send_keys("360010")
                time.sleep(0.3)
                dep_input.send_keys(Keys.ENTER)
                logging.info("Поле МО заполнено новым значением: 360010")

            label_target = wait.until(EC.presence_of_element_located(
                (By.XPATH, "//label[contains(text(), 'Цель посещения (региональная): *')]")
            ))
            select_target = label_target.find_element(By.XPATH, "./following-sibling::div//div[contains(@class,'Select-control')]")

            existing_value_target = driver.execute_script("""
                const container = arguments[0];
                const selected = container.querySelector('.Selected-item');
                return selected ? selected.innerText.trim() : '';
            """, select_target)

            if "1" in existing_value_target:
                driver.execute_script("arguments[0].scrollIntoView(true);", select_target)
                select_target.click()
                time.sleep(0.3)
                target_input = select_target.find_element(By.TAG_NAME, "input")
                target_input.send_keys("2")
                time.sleep(0.3)
                target_input.send_keys(Keys.ENTER)
                logging.info("Поле Цель заполнено новым значением: 2 Консультативная")
            else:
                logging.info(f"Поле Цель уже заполнено: {existing_value_target}")

            try:
                label_result = wait.until(EC.presence_of_element_located(
                    (By.XPATH, "//label[contains(text(), 'Результат: *')]")
                ))
                select_result = label_result.find_element(
                    By.XPATH, "./following-sibling::div//div[contains(@class,'Select-control')]"
                )

                existing_value_result = driver.execute_script("""
                    const container = arguments[0];
                    const selected = container.querySelector('.Selected-item');
                    return selected ? selected.innerText.trim() : '';
                """, select_result)
                logging.info(f"Текущее значение поля 'Результат': {existing_value_result}")

                if "305" in existing_value_result:
                    time.sleep(0.3)
                    driver.execute_script("arguments[0].scrollIntoView(true);", select_result)
                    select_result.click()
                    time.sleep(0.3)
                    result_input = select_result.find_element(By.TAG_NAME, "input")
                    result_input.send_keys("304")
                    time.sleep(0.3)
                    result_input.send_keys(Keys.ENTER)
                    logging.info("Поле результат заполнено новым значением: 304")
                elif ("306" in existing_value_result):
                    time.sleep(0.3)
                    driver.execute_script("arguments[0].scrollIntoView(true);", select_result)
                    select_result.click()
                    time.sleep(0.3)
                    result_input = select_result.find_element(By.TAG_NAME, "input")
                    result_input.send_keys("304")
                    time.sleep(0.3)
                    result_input.send_keys(Keys.ENTER)
                    logging.info("Поле результат заполнено новым значением: 304")

            except Exception as e:
                logging.info(f"Поле 'Госпитализация' отсутствует или недоступно: {e}")

            save_btn = wait.until(EC.element_to_be_clickable((By.ID, "save-button")))
            save_btn.click()
            time.sleep(1)

    finally:
        logging.info("Закрываю браузер...")
        driver.quit()


# ================= ПЕРЕЗАПУСК ПРИ ОШИБКЕ =================
while True:
    try:
        run_script()
        break  # если run_script завершился нормально, выходим из цикла
    except Exception as e:
        logging.error(f"Произошла ошибка: {e}. Перезапуск скрипта...")
        time.sleep(5)
        continue
