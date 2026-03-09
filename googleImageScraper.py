import selenium
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import requests
import shutil
import hashlib
import os
import io
import time
from PIL import Image

# ==========================================
# PENGATURAN (SILAKAN UBAH BAGIAN INI)
# ==========================================

SEARCH_QUERY = 'Botol HCl pembersih kloset'         # Kata kunci pencarian gambar
MAX_IMAGES = 10                                     # Jumlah maksimal gambar yang ingin didownload
DOWNLOAD_FOLDER = r'isi folder download'            # Lokasi folder penyimpanan


wd = webdriver.Chrome(service=Service(ChromeDriverManager().install()))

class GoogleScraper():
    '''Downloades images from google based on the query.
       webdriver - Selenium webdriver
       max_num_of_images - Maximum number of images that we want to download
    '''
    def __init__(self, webdriver:webdriver, max_num_of_images:int):
        self.wd = webdriver
        self.max_num_of_images = max_num_of_images

    def _scroll_to_the_end(self):

        scroll_attempts = (self.max_num_of_images // 50) + 1
        for _ in range(scroll_attempts):
            self.wd.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            try:
                show_more_button = self.wd.find_element(By.CSS_SELECTOR, ".mye4qd")
                if show_more_button.is_displayed():
                    self.wd.execute_script("arguments[0].click();", show_more_button)
                    time.sleep(2)
            except Exception:
                pass

    def _build_query(self, query:str):
        return f"https://www.google.com/search?safe=off&site=&tbm=isch&source=hp&q={query}&oq={query}&gs_l=img"

    def _get_info(self, query: str):
        image_urls = set()

        self.wd.get(self._build_query(query))
        self._scroll_to_the_end()


        thumbnails = self.wd.find_elements(By.XPATH, "//div[h3]//img[contains(@class, 'YQ4gaf')]")

        print(f"Found {len(thumbnails)} images...")
        print(f"Getting the links...")

        success_count = 0
        for i in range(len(thumbnails)):
            if success_count >= self.max_num_of_images:
                break

            try:
                thumbnails_elements = self.wd.find_elements(By.XPATH, "//div[h3]//img[contains(@class, 'YQ4gaf')]")
                if i >= len(thumbnails_elements):
                    break
                img = thumbnails_elements[i]
                self.wd.execute_script("arguments[0].click();", img)
            except Exception as e:
                continue

            best_src = None
            max_wait_time = 15.0
            start_wait = time.time()
            
            while time.time() - start_wait < max_wait_time:
                images = self.wd.find_elements(By.CSS_SELECTOR, 'img.sFlh5c, img[jsname="kn3ccd"]')
                
                for image in images:
                    try:
                        src = image.get_attribute('src')
                        if src and 'http' in src and src not in image_urls:
                            if 'encrypted' not in src:
                                best_src = src
                                break 
                            elif best_src is None:
                                best_src = src
                    except Exception:
                        pass
                
                if best_src and 'encrypted' not in best_src:
                    break
                    
                time.sleep(0.1) 

            if best_src:
                image_urls.add(best_src)
                success_count += 1
                if success_count % 5 == 0:
                    print(f"Found {success_count}/{self.max_num_of_images} unique links so far...")

        return image_urls

    def download_image(self, folder_path:str, url:str):
        try:
            image_content = requests.get(url).content

        except Exception as e:
            print(f"ERROR: Could not download {url} - {e}")

        try:
            image_file = io.BytesIO(image_content)
            image = Image.open(image_file)
            
            ext = 'jpg'
            if image.format:
                ext = image.format.lower()
                if ext == 'jpeg':
                    ext = 'jpg'

            file = os.path.join(folder_path, hashlib.sha1(image_content).hexdigest()[:10] + '.' + ext)

            with open(file, 'wb') as f:
                f.write(image_content)
            print(f"SUCCESS: saved {url} - as {file}")

        except Exception as e:
            print(f"ERROR: Could not save {url} - {e}")

    def scrape_images(self, query:str, folder_path:str):
        folder = os.path.join(folder_path, '_'.join(query.lower().split(' ')))

        if not os.path.exists(folder):
            os.makedirs(folder)

        image_info = self._get_info(query)
        print(f"Downloading images...")

        for image in image_info:
            self.download_image(folder, image)

        print(f"\nSelesai! {len(image_info)} gambar berhasil disimpan di folder: {folder}")


if __name__ == '__main__':
    scraper = GoogleScraper(wd, MAX_IMAGES)
    
    try:
        scraper.scrape_images(SEARCH_QUERY, DOWNLOAD_FOLDER)
    finally:
        wd.quit()