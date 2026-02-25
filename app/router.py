import os
import shutil
from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, status
from loguru import logger as log

from app.email.service import EmailService
from app.email.shemas.email import (
    ResponseFormatAi,
    SingleEmailRequest,
    SystemPromptUpdateRequest,
    TestEmailRequest,
)


router = APIRouter(tags=["AI-Email"])

UPLOAD_DIR = "app/email/docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class EmailRouter:

    @staticmethod
    def tasks(letters):
        for letter in letters:
            try:
                if not letter["company_email"]:
                    continue

                ai_response: ResponseFormatAi = EmailService().generate(
                    content=letter["text"]
                )

                EmailService().send_email(
                    to_email=letter["company_email"],
                    subject=ai_response.title,
                    body=ai_response.content,
                )
            except Exception as e:
                log.error(f"Error in background task for {letter.get('company_email')}: {e}")


def _validate_email_or_raise(email: str) -> str:
    normalized_email = email.strip()
    if not EmailService.is_valid_email(normalized_email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Некорректный формат email.",
        )
    return normalized_email


@router.post(
        "/generate",
        name="Отправка писемь с помощью ИИ из .odt файла")
async def generate_email(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    if not file.filename or not file.filename.endswith(".odt"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Поддерживаются только .odt файлы.",
        )

    file_path = os.path.join(UPLOAD_DIR, file.filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        contents = EmailService().read_odt(file_path)
        letters = EmailService().extract_letters_with_email(contents)

        background_tasks.add_task(
            EmailRouter.tasks,
            letters
        )
    except Exception as e:
        log.error(f"Error while processing .odt file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не удалось обработать файл.",
        )

    return {"message": "Файл загружен. Письма в процессе генерации и отправки."}


@router.post(
    "/send-test",
    name="Отправка тестового письма",
    description="Генерирует письмо через ИИ по исходному тексту и отправляет на указанную почту.",
)
def send_test_email(payload: TestEmailRequest):
    to_email = _validate_email_or_raise(payload.to_email)
    source_text = payload.source_text.strip()

    try:
        ai_response: ResponseFormatAi = EmailService().generate(content=source_text)
        EmailService().send_email(
            to_email=to_email,
            subject=ai_response.title,
            body=ai_response.content,
        )
        return {
            "message": f"Тестовое письмо отправлено на {to_email}.",
            "subject": ai_response.title,
            "content": ai_response.content,
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        log.error(f"Error sending test email: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не удалось сгенерировать и отправить тестовое письмо.",
        )


@router.post(
    "/send-single",
    name="Отправка одиночного письма",
    description="Отправляет одиночное письмо без генерации через ИИ.",
)
def send_single_email(payload: SingleEmailRequest):
    to_email = _validate_email_or_raise(payload.to_email)
    subject = payload.subject.strip()
    body = payload.body.strip()

    if not subject:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Тема письма не может быть пустой.",
        )
    if not body:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Текст письма не может быть пустым.",
        )

    try:
        EmailService().send_email(
            to_email=to_email,
            subject=subject,
            body=body,
        )
        return {"message": f"Письмо отправлено на {to_email}."}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        log.error(f"Error sending single email: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не удалось отправить письмо.",
        )


@router.put(
    "/system-prompt",
    name="Обновить системный промпт",
    description="Полностью заменяет системный промпт, используемый для генерации писем.",
)
def update_system_prompt(payload: SystemPromptUpdateRequest):
    try:
        EmailService().set_system_prompt(payload.prompt)
        return {"message": "Системный промпт успешно обновлен."}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        log.error(f"Error updating system prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не удалось обновить системный промпт.",
        )


@router.get(
    "/system-prompt",
    name="Получить системный промпт",
    description="Возвращает текущий системный промпт, используемый для генерации писем.",
)
def get_system_prompt():
    try:
        return {"prompt": EmailService().get_system_prompt()}
    except Exception as e:
        log.error(f"Error getting system prompt: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не удалось получить системный промпт.",
        )


@router.get(
        "/health", 
        name="Проверка работоспособности платформы",
        description="Проверка работоспособности сервиса (работа планшета с ИИ и сервиса)"
    )
def health():
    return {"status": "ok"}
