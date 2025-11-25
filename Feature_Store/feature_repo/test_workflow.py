import subprocess
from datetime import datetime
import pandas as pd
from feast import FeatureStore

# test_workflow_fixed.py - обновите функцию run_demo()

def run_demo():
    # Инициализация Feature Store
    store = FeatureStore(repo_path=".")

    print("\n=== Feast Feature Store Demo ===\n")

    # Добавляем тестовые данные для онлайн-хранилища
    add_test_data_for_online_store(store)

    # Тестирование новых Feature Views
    print("\n--- Testing New Feature Views ---")
    
    # 1. Тестирование driver_performance_metrics
    print("\n--- Driver Performance Metrics ---")
    test_feature_view(store, "driver_performance_metrics", ["conv_rate", "acc_rate", "avg_daily_trips"])
    
    # 2. Тестирование driver_operations  
    print("\n--- Driver Operations ---")
    test_feature_view(store, "driver_operations", ["avg_daily_trips"])
    
    # 3. Тестирование advanced_driver_metrics (on-demand)
    print("\n--- Advanced Driver Metrics (On-Demand) ---")
    test_on_demand_features(store)

    # Получение исторических данных для тренировки модели
    print("\n--- Historical features for training ---")
    fetch_historical_features_safe(store)

    # Материализация признаков в онлайн-хранилище
    print("\n--- Load features into online store ---")
    store.materialize_incremental(end_date=datetime.now())

    # Тестирование Feature Services
    print("\n--- Testing Feature Services ---")
    test_feature_services(store)

    # Получение онлайн-признаков
    print("\n--- Online features ---")
    fetch_online_features_safe(store)

    print("\n🎉 --- Demo completed successfully! ---")

def test_feature_view(store: FeatureStore, feature_view_name: str, features: list):
    """Тестирование конкретного Feature View"""
    entity_df = pd.DataFrame.from_dict({
        "driver_id": [1001, 1002, 1003],
        "event_timestamp": [
            datetime(2021, 4, 12, 10, 59, 42),
            datetime(2021, 4, 12, 8, 12, 10),
            datetime(2021, 4, 12, 16, 40, 26),
        ],
    })
    
    feature_list = [f"{feature_view_name}:{feature}" for feature in features]
    
    try:
        training_df = store.get_historical_features(
            entity_df=entity_df,
            features=feature_list,
        ).to_df()
        print(f"✅ {feature_view_name} - SUCCESS")
        print(training_df[['driver_id', 'event_timestamp'] + features].head())
    except Exception as e:
        print(f"❌ {feature_view_name} - ERROR: {e}")

def test_on_demand_features(store: FeatureStore):
    """Тестирование on-demand Feature Views"""
    entity_df = pd.DataFrame.from_dict({
        "driver_id": [1001, 1002, 1003],
        "event_timestamp": [
            datetime(2021, 4, 12, 10, 59, 42),
            datetime(2021, 4, 12, 8, 12, 10),
            datetime(2021, 4, 12, 16, 40, 26),
        ],
        "val_to_add": [1, 2, 3],
        "val_to_add_2": [10, 20, 30],
    })
    
    try:
        training_df = store.get_historical_features(
            entity_df=entity_df,
            features=[
                "advanced_driver_metrics:weighted_performance_score",
                "advanced_driver_metrics:trip_efficiency_ratio", 
                "advanced_driver_metrics:composite_driver_score",
            ],
        ).to_df()
        print("✅ advanced_driver_metrics - SUCCESS")
        result_cols = ['weighted_performance_score', 'trip_efficiency_ratio', 'composite_driver_score']
        print(training_df[['driver_id'] + result_cols].head())
    except Exception as e:
        print(f"❌ advanced_driver_metrics - ERROR: {e}")

def test_feature_services(store: FeatureStore):
    """Тестирование Feature Services"""
    entity_df = pd.DataFrame.from_dict({
        "driver_id": [1001, 1002, 1003],
        "event_timestamp": [
            datetime(2021, 4, 12, 10, 59, 42),
            datetime(2021, 4, 12, 8, 12, 10),
            datetime(2021, 4, 12, 16, 40, 26),
        ],
        "val_to_add": [1, 2, 3],
        "val_to_add_2": [10, 20, 30],
    })
    
    services_to_test = [
        "driver_advanced_analytics",
        "driver_monitoring", 
        "driver_activity_v1"
    ]
    
    for service_name in services_to_test:
        try:
            features = store.get_historical_features(
                entity_df=entity_df,
                features=store.get_feature_service(service_name),
                full_feature_names=True  # Используем полные имена чтобы избежать конфликтов
            ).to_df()
            print(f"✅ {service_name} - SUCCESS")
            print(f"   Features: {list(features.columns)}")
            print(f"   Shape: {features.shape}")
        except Exception as e:
            print(f"❌ {service_name} - ERROR: {e}")

def fetch_historical_features_safe(store: FeatureStore):
    """Безопасное получение исторических признаков"""
    entity_df = pd.DataFrame.from_dict({
        "driver_id": [1001, 1002, 1003],
        "event_timestamp": [
            datetime(2021, 4, 12, 10, 59, 42),
            datetime(2021, 4, 12, 8, 12, 10),
            datetime(2021, 4, 12, 16, 40, 26),
        ],
        "label_driver_reported_satisfaction": [1, 5, 3],
        "val_to_add": [1, 2, 3],
        "val_to_add_2": [10, 20, 30],
    })

    training_df = store.get_historical_features(
        entity_df=entity_df,
        features=[
            "driver_hourly_stats:conv_rate",
            "driver_hourly_stats:acc_rate", 
            "driver_operations:avg_daily_trips",
            "advanced_driver_metrics:composite_driver_score",
        ],
    ).to_df()
    print("✅ Historical features retrieved successfully")
    selected_cols = ['driver_id', 'conv_rate', 'acc_rate', 'avg_daily_trips', 'composite_driver_score']
    available_cols = [col for col in selected_cols if col in training_df.columns]
    print(training_df[available_cols].head())

# В функции fetch_online_features_safe() измените entity_rows:

def fetch_online_features_safe(store):
    """Безопасное получение онлайн-признаков"""
    entity_rows = [
        {
            "driver_id": 1001,  # Используем ID которые есть в тестовых данных
        },
        {
            "driver_id": 1002,
        },
        {
            "driver_id": 1003,
        }
    ]

    features_to_fetch = [
        "driver_performance_metrics:conv_rate",
        "driver_performance_metrics:acc_rate",
        "driver_operations:avg_daily_trips",
    ]

    try:
        returned_features = store.get_online_features(
            features=features_to_fetch,
            entity_rows=entity_rows,
        ).to_dict()
        
        print("✅ Online features retrieved successfully:")
        for key, value in sorted(returned_features.items()):
            if key not in ['driver_id']:  # Показываем только фичи
                print(f"   {key}: {value}")
    except Exception as e:
        print(f"❌ Online features error: {e}")

# Добавьте этот код в конец test_workflow_fixed.py перед if __name__ == "__main__":

def add_test_data_for_online_store(store):
    """Добавление тестовых данных с актуальными timestamp'ами для онлайн-хранилища"""
    print("\n--- Adding test data for online store ---")
    
    # Создаем DataFrame с текущим временем
    current_time = datetime.now()
    test_data = pd.DataFrame({
        "driver_id": [1001, 1002, 1003],
        "event_timestamp": [current_time] * 3,
        "created": [current_time] * 3,
        "conv_rate": [0.85, 0.92, 0.78],
        "acc_rate": [0.88, 0.95, 0.82],
        "avg_daily_trips": [450, 520, 380],
    })
    
    # Сохраняем в parquet файл (добавляем к существующим данным)
    try:
        existing_data = pd.read_parquet("data/driver_stats.parquet")
        combined_data = pd.concat([existing_data, test_data], ignore_index=True)
        combined_data.to_parquet("data/driver_stats.parquet")
        print("✅ Test data added successfully")
    except Exception as e:
        print(f"❌ Error adding test data: {e}")

if __name__ == "__main__":
    run_demo()