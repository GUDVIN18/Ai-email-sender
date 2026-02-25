from pydantic import BaseModel, Field
from dataclasses import dataclass
from typing import List
import os
from dotenv import load_dotenv


@dataclass
class ResponseFormatAi(BaseModel):
    reasoning: str = Field(
        description=(
            "Проанализируй входные данные (название продукта/компании и цель обращения) "
            "и сформируй деловую позицию от лица Золотухина Ильи Анатольевича, "
            "руководителя ЗАО «Спецстрой-2». Определи, зачем компании нужен продукт, "
            "какую выгоду и ценность можно подчеркнуть, какие аспекты важно усилить "
            "(тендеры, объем данных, специфика линейных объектов, госзаказ 44-ФЗ и 223-ФЗ). "
            "Сформируй стратегию письма: крючок, аргументацию и акцент на партнерстве."
        )
    )
    title: str = Field(
        description=(
            "Краткий и профессиональный заголовок исходящего делового письма "
            "от ЗАО «Спецстрой-2» во внешнюю компанию. Заголовок должен отражать "
            "интерес к продукту, тестированию или партнерству."
        )
    )
    content: str = Field(
        description=(
            "Полный текст исходящего делового письма строго по заданной структуре: "
            "1) Приветствие «Добрый день!», "
            "2) Интро с фиксированным представлением компании (без изменений), "
            "3) Крючок с упоминанием продукта и цели использования, "
            "4) Маркированный список из трех пунктов (тестовый доступ/демо, адаптация под специфику, партнерство), "
            "5) Усиление с упоминанием штата более 100 специалистов и экспертизы, "
            "6) Призыв к действию, "
            "7) Подпись строго без изменений. "
            "Письмо должно быть написано от лица Ильи Анатольевича, не от лица сервиса, "
            "без изменения подписи и без обращения к самому себе."
        )
    )


class TestEmailRequest(BaseModel):
    to_email: str = Field(
        os.getenv("ILYA_EMAIL"),
        description="Email для отправки тестового письма.",
        examples=["zvzvzvip@gmail.com"],
    )
    source_text: str = Field(
        ...,
        min_length=10,
        description="Исходный текст, который будет использован ИИ для генерации письма.",
    )


class SingleEmailRequest(BaseModel):
    to_email: str = Field(
        ...,
        description="Email получателя одиночного письма.",
        examples=["recipient@example.com"],
    )
    subject: str = Field(
        ...,
        min_length=1,
        description="Тема письма.",
    )
    body: str = Field(
        ...,
        min_length=1,
        description="Текст письма.",
    )


class SystemPromptUpdateRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=10,
        description="Новый системный промпт для генерации писем ИИ.",
    )
