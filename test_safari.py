from selenium import webdriver
import sys

try:
    driver = webdriver.Safari()
    print('Safari 连接成功！')
    driver.quit()
    sys.exit(0)
except Exception as e:
    print('错误:', str(e))
    sys.exit(1)
