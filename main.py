import time
import logging
from worker import run_script

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)

if __name__ == "__main__":
    attempt = 0
    max_attempts = 10        # максимум полных перезапусков
    delay_between = 5        # пауза между перезапусками (сек)

    while attempt < max_attempts:
        try:
            run_script()     # полный цикл: браузер -> авторизация -> фильтры -> обработка
            break            # если отработал без исключений — выходим
        except Exception:
            attempt += 1
            logging.info(f"Перезапуск попытка {attempt}/{max_attempts} через {delay_between} сек...")
            time.sleep(delay_between)
    else:
        logging.error("❌ Скрипт завершился с ошибкой после всех попыток")
