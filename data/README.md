# Данные для LSTM/GRU

Набор: [Chocolate Sales Dataset 2023–2024](https://www.kaggle.com/datasets/ssssws/chocolate-sales-dataset-2023-2024).

Для запуска поместите файлы `sales.csv` и `products.csv` из набора в папку `data/chocolate_sales_2023_2024`. Установите зависимости из `requirements.txt` и запускайте ноутбук из папки `notebooks`.

# Данные для PatchTST/N-BEATS/LightGBM

Используется тот же набор [Chocolate Sales Dataset 2023–2024](https://www.kaggle.com/datasets/ssssws/chocolate-sales-dataset-2023-2024). 

Для запуска поместите файлы `sales.csv` и `products.csv` из набора в папку `data/chocolate_sales_2023_2024`. Установите зависимости из `requirements.txt` и запускайте ноутбук `ML_PatchTST_NBEATS_LightGBM_Понкратов.ipynb` из папки `notebooks`.

В ноутбуке реализованы PatchTST, N-BEATS и LightGBM для прогнозирования дневной выручки Mars на 28 дней по истории за 56 дней. Временное разбиение и метрики соответствуют эксперименту LSTM/GRU. Параметры выбираются на валидации, итоговые результаты оцениваются на тесте.