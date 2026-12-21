
import logging
import sys

from settings import DATA_DIR, LOG_DIR, OUTPUT_DIR
from steps.calculate_expected_stock import calculate_expected_stock
from steps.compare_stock import compare_stock
from steps.errors import DataError, ReportError
from steps.extra_checks import calculate_value, check_reorder_level, find_high_waste
from steps.find_duplicates import find_duplicates
from steps.find_missing import find_missing
from steps.find_negative_stock import find_negative_stock
from steps.find_unusual_usage import find_unusual_usage
from steps.log_setup import setup_logging
from steps.read_data import read_bills, read_csv, read_items, read_transactions
from steps.suggest_reason import suggest_reason
from steps.write_report import count_statuses, make_report
logger = logging.getLogger(__name__)


class StockChecker:
    """Holds the data and calls the step functions one by one."""

    def __init__(self, data_dir=DATA_DIR, output_dir=OUTPUT_DIR):
        self.data_dir = data_dir
        self.output_dir = output_dir
        self.items = {}
        self.transactions = []
        self.bills = []
        self.rejected = []          # rows that could not be used: (file, row, reason)
        self.expected = {}
        self.result = {}
        self.problems = []          # (item, code, message)
        self.missing_ids = []

    def load_data(self):
        inventory_rows = read_csv(self.data_dir, "inventory.csv", ["item", "opening_qty"])
        transaction_rows = read_csv(self.data_dir, "transactions.csv",
                                    ["transaction_id", "date", "item", "type", "quantity"])
        bill_rows = read_csv(self.data_dir, "supplier_bills.csv", ["bill_no", "item", "quantity"], optional=True)

        self.items = read_items(inventory_rows, self.rejected)
        self.transactions = read_transactions(transaction_rows, self.items, self.rejected)
        self.bills = read_bills(bill_rows, self.items, self.rejected)
        logger.info("Data ready: %d item(s), %d transaction(s), %d bill(s), %d rejected row(s)",
                    len(self.items), len(self.transactions), len(self.bills), len(self.rejected))

    def check_stock(self):
        self.expected = calculate_expected_stock(self.items, self.transactions)
        self.result = compare_stock(self.items, self.expected)
        calculate_value(self.items, self.result)

        used_ids = [t[0] for t in self.transactions]
        used_ids += [str(r[1]).upper() for r in self.rejected if r[0] == "transactions.csv"]   # a rejected row used its number too
        bill_problems, self.missing_ids = find_missing(self.transactions, self.bills, used_ids)

        self.problems = (find_duplicates(self.transactions) + bill_problems
                         + find_negative_stock(self.items, self.transactions)
                         + find_unusual_usage(self.transactions)
                         + find_high_waste(self.transactions)
                         + check_reorder_level(self.items, self.result))

        for item in self.items:
            found = [(code, text) for name, code, text in self.problems if name == item]
            self.result[item]["reasons"] = suggest_reason(self.result[item]["status"], found, self.result[item]["note"])

    def save_report(self):
        self.report_path = make_report(
        self.items,
        self.expected,
        self.result,
        self.problems,
        self.missing_ids,
        self.rejected,
        self.bills
    )

    def log_result(self):
        """The terminal shows only logs, so every item becomes one log line."""
        for item in self.items:
            row = self.result[item]
            found = [text for name, code, text in self.problems if name == item]
            diff = "-" if row["difference"] is None else f"{row['difference']:+g}"
            if row["status"] == "MATCH" and not found:
                logger.info("%-10s MATCH", item)
            else:
                logger.warning("%-10s %s (%s): %s", item, row["status"], diff, "; ".join(found) or row["reasons"][-1])
        if self.missing_ids:
            logger.warning("Missing transaction ids: %s", self.missing_ids)
        counts = count_statuses(self.result)
        logger.info("Summary: %s", ", ".join(f"{n} {status}" for status, n in counts.items()))

    def run(self):
        logger.info("Run started")
        self.load_data()
        self.check_stock()
        self.log_result()
        self.save_report()
        logger.info("Run finished")


def main():
    setup_logging(LOG_DIR)
    try:
        StockChecker().run()
    except (DataError, ReportError) as error:        # expected problems: bad file, no permission ...
        logging.error("Stopped: %s", error)
        return 1
    except KeyboardInterrupt:
        logging.error("Stopped by the user")
        return 130
    except Exception:                                # a real bug: the full details go to the log file
        logging.exception("Unexpected error. Details are in logs/stock_check.log")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
<<<<<<< HEAD
print("Python Application - f2git ")
# Feature One change
=======
print("Python Application - Updated from GitHub")
<<<<<<< HEAD

# Feature Two - Updated inventory validation
>>>>>>> feature/python-two
=======
# Feature One change

>>>>>>> 13cbf659e3605831b43096a8807095982b73e63e
