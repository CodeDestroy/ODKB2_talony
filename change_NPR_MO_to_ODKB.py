import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


# ============ НАСТРОЙКИ ============
URL = "http://10.36.0.142:9000/"   # <-- сюда вставь адрес входа в webOMS
USERNAME = "admin_odkb2"             # <-- логин
PASSWORD = "7y6HJnb"            # <-- пароль
ORG_NAME = '360010 БУЗ ВО "ОДКБ №2"'


# ============ ЗАПУСК БРАУЗЕРА ============
driver = webdriver.Chrome(ChromeDriverManager().install())
wait = WebDriverWait(driver, 15)

# 1. Авторизация
driver.get(URL)
wait.until(EC.presence_of_element_located((By.NAME, "username"))).send_keys(USERNAME)
driver.find_element(By.NAME, "password").send_keys(PASSWORD + Keys.ENTER)

# 2. Ждём загрузку таблицы талонов
wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))


# ============ ОСНОВНОЙ ЦИКЛ ============
while True:
    # 3. Находим индекс колонки "МО, направившая"
    headers = driver.find_elements(By.CSS_SELECTOR, "thead th span.jss1590")
    mo_index = None
    for idx, h in enumerate(headers):
        if h.text.strip() == "МО, направившая":
            mo_index = idx
            break
    if mo_index is None:
        raise Exception("Не найдена колонка 'МО, направившая'")

    # 4. Ищем первую строку с "-"
    rows = driver.find_elements(By.CSS_SELECTOR, "tbody tr")
    target_row = None
    for r in rows:
        cells = r.find_elements(By.TAG_NAME, "td")
        if len(cells) > mo_index and cells[mo_index].text.strip() == "-":
            target_row = r
            break

    if not target_row:
        print("✅ Нет талонов для исправления — работа завершена")
        break

    # 5. Кликаем по строке
    target_row.click()

    # 6. Ждём карточку талона и открываем dropdown
    dropdown_input = wait.until(EC.element_to_be_clickable((By.ID, "reference-org")))
    dropdown_input.click()
    time.sleep(0.5)

    # Вводим часть названия (чтобы появился список)
    dropdown_input.send_keys("360010")

    # Ждём и выбираем нужную опцию
    option = wait.until(EC.element_to_be_clickable((
        By.XPATH, "//*[contains(@class,'Select-option') and contains(text(), 'ОДКБ №2')]"
    )))
    option.click()

    # 7. Жмём "Сохранить (F2)"
    save_btn = driver.find_element(By.ID, "save-button")
    save_btn.click()

    # 8. Ждём возврата в таблицу
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))


# Завершение работы
driver.quit()
