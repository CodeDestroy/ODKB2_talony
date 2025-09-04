import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support import expected_conditions as EC

from config import (
    URL, USERNAME, PASSWORD,
    DATE_START, DATE_END, DEPARTMENT_NAME,
    MAX_CLAIMS, SHORT_SLEEP, MID_SLEEP, LONG_SLEEP
)
from utils import (
    init_driver, wait_for_table_data, wait_for_claim_loaded,
    get_next_unprocessed_row, click_search_again
)


def run_script():
    logging.info("=== Запуск нового сеанса Selenium ===")

    driver, wait = init_driver()

    try:
        # ---------- 1. Авторизация ----------
        logging.info("Открываю сайт и выполняю авторизацию...")
        driver.get(URL)

        wait.until(EC.presence_of_element_located((By.NAME, "login"))).send_keys(USERNAME)
        driver.find_element(By.NAME, "password").send_keys(PASSWORD, Keys.ENTER)
        time.sleep(MID_SLEEP)  # ожидаем редирект/загрузку главной

        # ---------- 2. Установка фильтров ----------
        logging.info("Устанавливаю фильтры поиска...")
        time.sleep(LONG_SLEEP * 2)  # страница с фильтрами может грузиться долго

        # Ввод дат
        start_input = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//label[contains(text(),'Начало')]/following::input[1]")
        ))
        end_input = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//label[contains(text(),'Окончание')]/following::input[1]")
        ))
        start_input.clear(); start_input.send_keys(DATE_START)
        end_input.clear();   end_input.send_keys(DATE_END)

        # Раскрываем фильтры (кликаем по первым двум toggle)
        toggles = wait.until(EC.presence_of_all_elements_located(
            (By.XPATH, "//div[contains(@class,'jss153') and contains(@class,'jss362')]")
        ))
        for toggle in toggles[:2]:
            toggle.click()
            time.sleep(SHORT_SLEEP)

        # Выбор подразделения
        label = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//label[contains(text(), 'Подразделение:')]")
        ))
        select_control = label.find_element(
            By.XPATH, "./following-sibling::div//div[contains(@class,'Select-control')]"
        )
        select_control.click()
        dep_input = select_control.find_element(By.TAG_NAME, "input")
        dep_input.send_keys(DEPARTMENT_NAME)
        time.sleep(SHORT_SLEEP)
        dep_input.send_keys(Keys.ENTER)

        # Поиск
        click_search_again(wait)
        time.sleep(LONG_SLEEP * 2)

        # Опционально подождать появления реальных данных
        try:
            wait_for_table_data(driver, timeout=60)
        except Exception:
            logging.info("Таблица не подтвердила загрузку данных — продолжаем, как в исходном скрипте")

        # ---------- 3. Обработка талонов ----------
        processed_claims = set()
        claim_counter = 0

        while True:
            if len(processed_claims) > MAX_CLAIMS:
                logging.info("✅ Все доступные талоны обработаны — работа завершена")
                break

            # Ищем следующую не обработанную строку
            target_row, claim_id = get_next_unprocessed_row(driver, processed_claims, timeout=60, claim_id_col_index=1)

            if not target_row:
                # Если новых строк нет — обновляем поисковую выдачу
                click_search_again(wait)
                time.sleep(LONG_SLEEP * 2)
                logging.info("✅ Все доступные талоны обработаны — обновляем страницу")
                continue

            processed_claims.add(claim_id)
            claim_counter += 1
            logging.info(f"Обрабатываю талон №{claim_counter} (ID: {claim_id})...")

            # Открываем карточку двойным кликом
            ActionChains(driver).double_click(target_row).perform()

            # Ждём загрузки карточки
            loaded_div = wait_for_claim_loaded(driver, timeout=60)
            logging.info(f"Талон {claim_id} загружен, текст: {loaded_div.text[:50]}")

            # ====== ОБРАБОТКА ПОЛЕЙ КАРТОЧКИ (как в твоём коде) ======

            # 1) Поле "№ направления" — ввод "-" и TAB
            driver.find_element(By.ID, "reference-number").send_keys('-', Keys.TAB)

            # 2) "Организация (направившая):"
            label_org = wait.until(EC.presence_of_element_located(
                (By.XPATH, "//label[contains(text(), 'Организация (направившая):')]")
            ))
            select_org = label_org.find_element(
                By.XPATH, "./following-sibling::div//div[contains(@class,'Select-control')]"
            )

            # Проверяем текущее значение
            existing_org_value = driver.execute_script("""
                const container = arguments[0];
                const selected = container.querySelector('.Selected-item');
                return selected ? selected.innerText.trim() : '';
            """, select_org)

            if existing_org_value:
                logging.info(f"Поле МО уже заполнено: {existing_org_value}")
            else:
                driver.execute_script("arguments[0].scrollIntoView(true);", select_org)
                select_org.click()
                time.sleep(SHORT_SLEEP)
                org_input = select_org.find_element(By.TAG_NAME, "input")
                org_input.send_keys("360010")
                time.sleep(SHORT_SLEEP)
                org_input.send_keys(Keys.ENTER)
                logging.info("Поле МО заполнено новым значением: 360010")

            # 3) "Цель посещения (региональная): *"
            label_target = wait.until(EC.presence_of_element_located(
                (By.XPATH, "//label[contains(text(), 'Цель посещения (региональная): *')]")
            ))
            select_target = label_target.find_element(
                By.XPATH, "./following-sibling::div//div[contains(@class,'Select-control')]"
            )

            existing_value_target = driver.execute_script("""
                const container = arguments[0];
                const selected = container.querySelector('.Selected-item');
                return selected ? selected.innerText.trim() : '';
            """, select_target)

            if "1" in existing_value_target:
                driver.execute_script("arguments[0].scrollIntoView(true);", select_target)
                select_target.click()
                time.sleep(SHORT_SLEEP)
                target_input = select_target.find_element(By.TAG_NAME, "input")
                target_input.send_keys("2")
                time.sleep(SHORT_SLEEP)
                target_input.send_keys(Keys.ENTER)
                logging.info("Поле Цель заполнено новым значением: 2 Консультативная")
            else:
                logging.info(f"Поле Цель уже заполнено: {existing_value_target}")

            # 4) "Результат: *"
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
                    time.sleep(SHORT_SLEEP)
                    driver.execute_script("arguments[0].scrollIntoView(true);", select_result)
                    select_result.click()
                    time.sleep(SHORT_SLEEP)
                    result_input = select_result.find_element(By.TAG_NAME, "input")
                    result_input.send_keys("304")
                    time.sleep(SHORT_SLEEP)
                    result_input.send_keys(Keys.ENTER)
                    logging.info("Поле результат заполнено новым значением: 304")

                elif "306" in existing_value_result:
                    time.sleep(SHORT_SLEEP)
                    driver.execute_script("arguments[0].scrollIntoView(true);", select_result)
                    select_result.click()
                    time.sleep(SHORT_SLEEP)
                    result_input = select_result.find_element(By.TAG_NAME, "input")
                    result_input.send_keys("305")
                    time.sleep(SHORT_SLEEP)
                    result_input.send_keys(Keys.ENTER)
                    logging.info("Поле результат заполнено новым значением: 305")

                else:
                    # как в твоём коде — ветка для 301 была закомментирована, оставим лог
                    logging.info("Поле 'Результат' не 305/306 — оставляем как есть")

            except Exception as e:
                logging.info(f"Поле 'Результат' отсутствует или недоступно: {e}")

            # ====== СОХРАНЕНИЕ ======
            save_btn = wait.until(EC.element_to_be_clickable((By.ID, "save-button")))
            save_btn.click()
            time.sleep(MID_SLEEP)

        logging.info("Работа завершена, закрываю браузер.")
        driver.quit()

    except Exception as e:
        logging.exception(f"Ошибка в работе скрипта: {e}")
        try:
            driver.quit()
        except Exception:
            pass
        # пробрасываем вверх, чтобы главный цикл сделал полный перезапуск
        raise
