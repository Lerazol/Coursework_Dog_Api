import json
import sys
from time import sleep

import requests
from tqdm import tqdm


class DogWork:

    def __init__(self, breed):
        self.breed = breed
        self.url_1 = f"https://dog.ceo/api/breed/{self.breed}/list" # url to of breeds list
        self.url_2 = f"https://dog.ceo/api/breed/{self.breed}/images/random" #url to get for one breed

    def get_list_breed(self): # method for getting a list of breeds
        response = requests.get(self.url_1)
        if response.json()['status'] != 'success':
            print('Порода не найдена')
            sys.exit()

        list_breed = response.json()['message']
        print(f'Существует список подпород: {",".join(list_breed)}' if list_breed else "Подпород нет")
        return list_breed

    def download_image_list(self, list_breed):  # the method of downloading the linr to get the image
        def download_one_image(url_api, name):  # function for getting a download link
            some_name = f"{self.breed}_{name}"  # named breeds + sub-breeds for named folders on Yandex Disk
            response = requests.get(url_api)
            image_url = response.json()['message']
            response = requests.get(image_url)
            image_data = response.content
            return (image_data, image_url, some_name, response)

        result = []

        if list_breed:
            names = list_breed
        else:
            names = [self.breed]

        for name in tqdm(names):
            if list_breed:
                url_api= f"https://dog.ceo/api/breed/{self.breed}/{name}/images/random"  # url for list images
            else:  # если одна картинка
                url_api = self.url_2

            result.append(download_one_image(url_api, name))
            sleep(1)

        print(f"Скачано {len(result)} картинок")
        return result

    def record_info(self, down_data):
        all_data = []

        for image_data, image_url, some_name, response in down_data:
            file_name = f"{some_name.split('_')[0]}"
            data = {
                "file_name": some_name,
                "file_size_bytes": response.headers['Content-Length'],
                "file_type": response.headers['Content-Type'],
                "last_modified": response.headers['Last-Modified'],
                "image_url": image_url
            }
            all_data.append(data)

        with open(f'{file_name}.json', 'w', encoding="utf-8") as new:
            json.dump(all_data, new, ensure_ascii=False, indent=4)

        print("Файл создан")
        return (image_data, some_name)


class YDBackup:
    base_url = "https://cloud-api.yandex.net/v1/disk/resources"
    down_url = 'https://cloud-api.yandex.net/v1/disk/resources/upload'

    def __init__(self, token, breed):
        self.headers = {"Authorization" : f"OAuth {token}"}
        self.breed = breed

    def create_folder(self):
        params = {"path": f'{self.breed}'}
        response = requests.put(self.base_url, params=params, headers=self.headers)

        HTTP_CREATED = 201
        HTTP_CONFLICT = 409

        if response.status_code == HTTP_CREATED:
            print("Папка создана")
            return True
        elif response.status_code == HTTP_CONFLICT:
            print("Папка уже существует")
            return True
        else:
            print(f"Ошибка создания папки: {response.status_code}")
            return False

    def save_file(self, down_data):
        for image_data, image_url, some_name, response in tqdm(down_data):
            params = {"path": f"{self.breed}/{some_name.split('_')[0]}_{image_url.split('/')[-1]}",
                      "overwrite": "true"}
            response = requests.get(self.down_url, params=params, headers=self.headers)

            if response.status_code != 200:
                print(f" Ошибка: {response.json()}")
                continue

            upload_url = response.json()['href']
            requests.put(upload_url, data = image_data)

        print("Данные на Яндекс.Диске")
        return True




def run():
    breed = input("Введите название породы для поиска (англ): ")
    token = input('Введите токен: ')

    dog_work = DogWork(breed)
    backup_image = YDBackup(token, breed)

    list_breed = dog_work.get_list_breed()
    down_data = dog_work.download_image_list(list_breed)
    record_data = dog_work.record_info(down_data)

    backup_image.create_folder()
    backup_image.save_file(down_data)


if __name__ == "__main__":
    run()