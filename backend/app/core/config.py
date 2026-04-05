from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = Field(default='Nutrition Food Backend', alias='APP_NAME')
    app_env: str = Field(default='development', alias='APP_ENV')
    app_host: str = Field(default='0.0.0.0', alias='APP_HOST')
    app_port: int = Field(default=8000, alias='APP_PORT')
    database_url: str = Field(
        default='postgresql+psycopg://nutrition:nutrition@localhost:5432/nutrition_db',
        alias='DATABASE_URL',
    )
    test_database_url: str = Field(
        default='postgresql+psycopg://nutrition:nutrition@localhost:5432/nutrition_test',
        alias='TEST_DATABASE_URL',
    )
    jwt_secret_key: str = Field(default='change-me', alias='JWT_SECRET_KEY')
    jwt_algorithm: str = 'HS256'
    jwt_access_token_expire_minutes: int = Field(default=120, alias='JWT_ACCESS_TOKEN_EXPIRE_MINUTES')
    admin_username: str = Field(default='admin', alias='ADMIN_USERNAME')
    admin_password: str = Field(default='admin123', alias='ADMIN_PASSWORD')
    open_food_facts_base_url: str = Field(
        default='https://world.openfoodfacts.org', alias='OPEN_FOOD_FACTS_BASE_URL'
    )
    open_food_facts_user_agent: str = Field(
        default='nutrition-backend/1.0 (contact: admin@example.com)', alias='OPEN_FOOD_FACTS_USER_AGENT'
    )
    usda_base_url: str = Field(default='https://api.nal.usda.gov/fdc/v1', alias='USDA_BASE_URL')
    usda_api_key: str = Field(default='', alias='USDA_API_KEY')
    tbca_base_url: str = Field(default='https://www.tbca.net.br', alias='TBCA_BASE_URL')
    taco_pdf_url: str = Field(default='https://nepa.unicamp.br/publicacoes/tabela-taco-pdf/', alias='TACO_PDF_URL')
    allow_public_fallback: bool = Field(default=False, alias='ALLOW_PUBLIC_FALLBACK')
    store_raw_payload: bool = Field(default=True, alias='STORE_RAW_PAYLOAD')
    default_language: str = Field(default='pt-BR', alias='DEFAULT_LANGUAGE')
    default_country: str = Field(default='BR', alias='DEFAULT_COUNTRY')
    default_page_size: int = Field(default=20, alias='DEFAULT_PAGE_SIZE')
    max_page_size: int = Field(default=100, alias='MAX_PAGE_SIZE')


@lru_cache
def get_settings() -> Settings:
    return Settings()
