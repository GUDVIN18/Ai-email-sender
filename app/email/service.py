import os
import re
import time
from pathlib import Path
from odf.opendocument import load
from odf import text
from odf import teletype
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
# from openai.types.chat.completion_create_params import WebSearchOptions
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from loguru import logger as log
from app.email.shemas.email import ResponseFormatAi


load_dotenv()

# client = OpenAI(
#     base_url=API_URL,
#     api_key="none"
# )


LETTER_PATTERN = r"(Письмо №\d+.*?)(?=\nПисьмо №\d+|\Z)"
EMAIL_PATTERN = r"\(\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\s*\)"
EMAIL_VALIDATION_PATTERN = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
SYSTEM_PROMPT_PATH = Path("app/email/context/instructions.txt")

class EmailService:
    @staticmethod
    def read_odt(path: str) -> str:
        doc = load(path)
        paragraphs = doc.getElementsByType(text.P)
        return "\n".join(teletype.extractText(p) for p in paragraphs)
    
    @staticmethod
    def split_letters(content: str) -> list[str]:
        letters = re.split(r"\n?Письмо №\d+.*?\n", content)
        return [l.strip() for l in letters if l.strip()]
    
    @staticmethod
    def send_email(to_email: str, subject: str, body: str) -> None:
        host = os.getenv("EMAIL_HOST")
        port = int(os.getenv("EMAIL_PORT", 587))
        user = os.getenv("EMAIL_HOST_USER")
        password = os.getenv("EMAIL_HOST_PASSWORD")
        use_tls = os.getenv("EMAIL_USE_TLS", "True") == "True"

        if not host or not user or not password:
            raise ValueError("SMTP конфигурация не задана (EMAIL_HOST, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD).")

        message = MIMEMultipart()
        message["From"] = user
        message["To"] = to_email
        message["Subject"] = subject

        message.attach(MIMEText(body, "plain", "utf-8"))

        try:
            with smtplib.SMTP(host, port, timeout=30) as server:
                if use_tls:
                    server.starttls()
                server.login(user, password)
                server.sendmail(user, to_email, message.as_string())
            log.success(f"Письмо успешно отправлено на {to_email}")
        except Exception as e:
            log.error(f"Ошибка отправки письма: {e}")
            raise
        
    @staticmethod
    def extract_letters_with_email(content: str):
        matches = re.finditer(LETTER_PATTERN, content, re.DOTALL)

        result = []

        for match in matches:
            block = match.group(1)

            email_match = re.search(EMAIL_PATTERN, block)
            company_email = email_match.group(1) if email_match else None

            result.append({
                "company_email": company_email,
                "text": block.strip()
            })

        return result

    @staticmethod
    def is_valid_email(email: str) -> bool:
        return bool(re.fullmatch(EMAIL_VALIDATION_PATTERN, email.strip()))

    @staticmethod
    def get_system_prompt() -> str:
        with open(SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def set_system_prompt(prompt: str) -> None:
        normalized_prompt = prompt.strip()
        if not normalized_prompt:
            raise ValueError("Системный промпт не может быть пустым.")

        with open(SYSTEM_PROMPT_PATH, "w", encoding="utf-8") as f:
            f.write(normalized_prompt + "\n")

    @staticmethod
    def generate(
            content: str
        ):
        start = time.time()
        instructions = EmailService.get_system_prompt()


        log.info(f"Успешно перешли к инициализации ИИ")
        agent = create_agent(
            model=ChatOpenAI(
                base_url=os.getenv("API_URL"),
                api_key="none",
                model=os.getenv("MODEL"),
                temperature=0.5,
                top_p=0.95,
            ),
            system_prompt=instructions,
            response_format=ResponseFormatAi,
        )
        response = agent.invoke(
            {"messages": 
                [
                    {"role": "user", "content": f"{content}"},
                ]
            }, 
        )
        end = time.time()
        log.info(f"Time generate: {end - start:.2f} seconds")
        log.success(f"{response['structured_response'].title}\n{response['structured_response'].content}")
        return response['structured_response']


if __name__ == "__main__":
    contents = EmailService().read_odt("app/email/docs/16_02_26.odt")
    
    letters = EmailService().extract_letters_with_email(contents)
    for letter in letters:
        # print("EMAIL",letter["company_email"])
        # print("TEXT", letter["text"])

        ai_response: ResponseFormatAi = EmailService().generate(
            content=letter["text"]
        )
        EmailService().send_email(
            to_email="ananjev.05@gmail.com",
            subject=ai_response.title,
            body=ai_response.content,
        )



