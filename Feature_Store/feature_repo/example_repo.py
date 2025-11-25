import os
from datetime import timedelta
import numpy as np
import pandas as pd
from feast import (
    Entity, FeatureService, FeatureView, Field, 
    FileSource, PushSource, RequestSource
)
from feast.on_demand_feature_view import on_demand_feature_view
from feast.types import Float32, Float64, Int64

REPO_PATH = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(REPO_PATH, "data")

# Сущность водителя
driver = Entity(name="driver", join_keys=["driver_id"])

# Источник данных
driver_stats_source = FileSource(
    name="driver_hourly_stats_source",
    path=os.path.join(DATA_PATH, "driver_stats.parquet"),
    timestamp_field="event_timestamp",
    created_timestamp_column="created",
)

# Базовые статистики водителя
driver_stats_fv = FeatureView(
    name="driver_hourly_stats",
    entities=[driver],
    ttl=timedelta(days=1),
    schema=[
        Field(name="conv_rate", dtype=Float32),
        Field(name="acc_rate", dtype=Float32),
        Field(name="avg_daily_trips", dtype=Int64),
    ],
    online=True,
    source=driver_stats_source,
    tags={"team": "driver_performance"},
)

# 1. Feature View: Показатели эффективности водителя
driver_performance_fv = FeatureView(
    name="driver_performance_metrics",
    entities=[driver],
    ttl=timedelta(days=2),
    schema=[
        Field(name="conv_rate", dtype=Float32),
        Field(name="acc_rate", dtype=Float32),
        Field(name="avg_daily_trips", dtype=Int64),
    ],
    online=True,
    source=driver_stats_source,
    tags={"team": "driver_analytics", "purpose": "performance_monitoring"},
)

# 2. Feature View: Операционные метрики
driver_operations_fv = FeatureView(
    name="driver_operations",
    entities=[driver],
    ttl=timedelta(hours=12),
    schema=[
        Field(name="avg_daily_trips", dtype=Int64),
    ],
    online=True,
    source=driver_stats_source,
    tags={"team": "operations", "purpose": "operational_metrics"},
)

# Источник для запросов в реальном времени
input_request = RequestSource(
    name="vals_to_add",
    schema=[
        Field(name="val_to_add", dtype=Int64),
        Field(name="val_to_add_2", dtype=Int64),
    ],
)

# Существующие трансформации (должны быть ОПРЕДЕЛЕНЫ ДО использования в FeatureService)
@on_demand_feature_view(
    sources=[driver_stats_fv, input_request],
    schema=[
        Field(name="conv_rate_plus_val1", dtype=Float64),
        Field(name="conv_rate_plus_val2", dtype=Float64),
    ],
)
def transformed_conv_rate(inputs: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame()
    df["conv_rate_plus_val1"] = inputs["conv_rate"] + inputs["val_to_add"]
    df["conv_rate_plus_val2"] = inputs["conv_rate"] + inputs["val_to_add_2"]
    return df

# 3. On-Demand Feature View: Расширенные метрики в реальном времени
@on_demand_feature_view(
    sources=[driver_performance_fv, input_request],
    schema=[
        Field(name="weighted_performance_score", dtype=Float64),
        Field(name="trip_efficiency_ratio", dtype=Float64),
        Field(name="composite_driver_score", dtype=Float64),
    ],
)
def advanced_driver_metrics(inputs: pd.DataFrame) -> pd.DataFrame:
    # Создаем новый DataFrame для результатов
    result_df = pd.DataFrame()
    
    # Берем значения из inputs и обрабатываем возможные None
    conv_rate = inputs["conv_rate"].fillna(0)
    acc_rate = inputs["acc_rate"].fillna(0)
    avg_trips = inputs["avg_daily_trips"].fillna(0)
    val_to_add = inputs["val_to_add"].fillna(0)
    val_to_add_2 = inputs["val_to_add_2"].fillna(0)
    
    # Взвешенный показатель эффективности
    result_df["weighted_performance_score"] = conv_rate * 0.7 + acc_rate * 0.3
    
    # Коэффициент эффективности поездок
    result_df["trip_efficiency_ratio"] = np.log1p(avg_trips) * conv_rate
    
    # Композитный показатель водителя
    result_df["composite_driver_score"] = (
        conv_rate * 0.5 + 
        acc_rate * 0.3 + 
        val_to_add * 0.1 + 
        val_to_add_2 * 0.1
    )
    
    return result_df

# Feature Services (теперь transformed_conv_rate определена)
driver_activity_v1 = FeatureService(
    name="driver_activity_v1",
    features=[
        driver_stats_fv[["conv_rate"]],
        transformed_conv_rate,
    ],
)

# Feature Service для расширенных метрик
driver_advanced_analytics = FeatureService(
    name="driver_advanced_analytics",
    features=[
        driver_performance_fv,
        advanced_driver_metrics,
    ],
    tags={"purpose": "advanced_analytics", "team": "data_science"},
)

# Feature Service для мониторинга
driver_monitoring = FeatureService(
    name="driver_monitoring",
    features=[
        driver_operations_fv,
        driver_performance_fv[["conv_rate", "acc_rate"]],
    ],
    tags={"purpose": "real_time_monitoring", "team": "operations"},
)

# Push source для потоковых данных
driver_stats_push_source = PushSource(
    name="driver_stats_push_source",
    batch_source=driver_stats_source,
)