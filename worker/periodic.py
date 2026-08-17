import time
import os
from worker_jobs import check_overdue_and_enqueue

INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))

if __name__ == "__main__":
    while True:
        try:
            check_overdue_and_enqueue()
        except Exception as e:
            print("worker error", e)
        time.sleep(INTERVAL)
