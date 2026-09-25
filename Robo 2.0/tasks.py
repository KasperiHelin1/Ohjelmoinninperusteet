from robocorp.tasks import task
from robocorp import browser

from RPA.HTTP import HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF
from RPA.Archive import Archive

import os
import time


@task
def order_robots_from_RobotSpareBin():
    """
    Complete robot orders, save receipts, screenshots,
    embed screenshot into PDF, and archive all receipts.
    """

    # Open website
    open_robot_order_website()

    # Load orders
    orders = get_orders("https://robotsparebinindustries.com/orders.csv")

    # Process each order
    for i, order in enumerate(orders):
        process_order(order)

        if i < len(orders) - 1:
            order_another_robot()

    # Archive receipts
    archive_receipts()


# ---------------------------------------------------------
# WEBSITE OPENING
# ---------------------------------------------------------

def open_robot_order_website():
    browser.goto("https://robotsparebinindustries.com/order-robots#/robot-order")

    # Close annoying modal
    browser.page().get_by_text("I guess so...").click()

    # Wait until form is ready
    browser.page().locator("#head").wait_for()


# ---------------------------------------------------------
# ORDER LOADING
# ---------------------------------------------------------

def get_orders(url):
    http = HTTP()
    http.download(url, "orders.csv", overwrite=True)

    tables = Tables()
    return tables.read_table_from_csv("orders.csv")


# ---------------------------------------------------------
# ORDER PROCESSING
# ---------------------------------------------------------

def process_order(order):
    fill_the_form(order)
    preview_robot()
    submit_order()

    # Save receipt
    pdf_file = store_receipt_as_pdf(order["Order number"])

    # Screenshot robot
    screenshot = screenshot_robot(order["Order number"])

    # Embed screenshot into PDF
    embed_screenshot_to_receipt(screenshot, pdf_file)


# ---------------------------------------------------------
# FORM FILLING
# ---------------------------------------------------------

def fill_the_form(order):
    page = browser.page()

    page.locator("#head").select_option(order["Head"])

    page.locator(
        f"input[type='radio'][name='body'][value='{order['Body']}']"
    ).check()

    page.locator("input[type='number']").fill(str(order["Legs"]))

    page.locator("#address").fill(order["Address"])


def preview_robot():
    browser.page().get_by_text("Preview").click()


# ---------------------------------------------------------
# SUBMIT ORDER
# ---------------------------------------------------------

def submit_order():
    page = browser.page()

    # Try submitting up to 5 times
    for attempt in range(5):
        page.locator("#order").click()
        time.sleep(1)

        # If error appears, retry
        if page.get_by_text("ERROR").is_visible():
            print(f"Submit failed, retrying... attempt {attempt + 1}")
            continue

        # Try waiting for receipt
        try:
            page.locator("#receipt").wait_for(timeout=5000)
            return  # Success!
        except:
            print(f"Receipt not visible, retrying... attempt {attempt + 1}")

    # If we get here, all attempts failed
    raise Exception("Failed to submit order after multiple attempts.")



# ---------------------------------------------------------
# ORDER ANOTHER ROBOT
# ---------------------------------------------------------

def order_another_robot():
    page = browser.page()

    order_another = page.locator("#order-another")
    order_another.wait_for(state="visible", timeout=60000)
    order_another.click()

    time.sleep(1)

    page.get_by_text("I guess so...").click()
    page.locator("#head").wait_for()


# ---------------------------------------------------------
# PDF RECEIPT
# ---------------------------------------------------------

def store_receipt_as_pdf(order_number):
    pdf = PDF()

    os.makedirs("output/receipts", exist_ok=True)

    pdf_file = f"output/receipts/receipt_{order_number}.pdf"

    html = browser.page().locator("#receipt").inner_html()

    pdf.html_to_pdf(html, pdf_file)

    return pdf_file


# ---------------------------------------------------------
# SCREENSHOT
# ---------------------------------------------------------

def screenshot_robot(order_number):
    os.makedirs("output/screenshots", exist_ok=True)

    screenshot_path = f"output/screenshots/robot_{order_number}.png"

    # Take screenshot (returns bytes)
    screenshot_bytes = browser.screenshot()

    # Save screenshot to file
    with open(screenshot_path, "wb") as f:
        f.write(screenshot_bytes)

    return screenshot_path



# ---------------------------------------------------------
# EMBED SCREENSHOT INTO PDF
# ---------------------------------------------------------

def embed_screenshot_to_receipt(screenshot, pdf_file):
    pdf = PDF()
    pdf.add_files_to_pdf(
        [screenshot],
        pdf_file,
        append=True
    )


# ---------------------------------------------------------
# ARCHIVE RECEIPTS
# ---------------------------------------------------------

def archive_receipts():
    archive = Archive()

    archive.archive_folder_with_zip(
        folder="output/receipts",
        archive_name="output/robot_receipts.zip"
    )
