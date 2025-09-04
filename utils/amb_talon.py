import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

def isAmbTalinLoaded(driver, timeout=60):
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
    
def setNPRNum(driver, value):
    driver.find_element(By.ID, "reference-number").send_keys(value + Keys.TAB)


