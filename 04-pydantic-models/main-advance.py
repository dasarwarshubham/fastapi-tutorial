from datetime import datetime, date
from enum import Enum
from typing import Annotated, List, Optional, Union, Literal, Dict, Any
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    HttpUrl,
    SecretStr,
    ConfigDict,
    field_validator,
    model_validator,
    computed_field,
    BeforeValidator,
    AfterValidator,
)

app = FastAPI(title="Pydantic Mastery with FastAPI", version="2.0.0")


# =====================================================================
# 1. ENUMS & CUSTOM ANNOTATED TYPES
# =====================================================================
class RoleEnum(str, Enum):
    ADMIN = "admin"
    USER = "user"
    MODERATOR = "moderator"


# Custom reusable type using Annotated + BeforeValidator / AfterValidator
def strip_whitespace(v: Any) -> Any:
    if isinstance(v, str):
        return v.strip()
    return v


def must_be_capitalized(v: str) -> str:
    if not v[0].isupper():
        raise ValueError("Must start with an uppercase letter")
    return v


CleanCapitalizedStr = Annotated[
    str,
    BeforeValidator(strip_whitespace),
    AfterValidator(must_be_capitalized),
    Field(min_length=2, max_length=50),
]


# =====================================================================
# 2. NESTED MODELS & FIELD CONSTRAINTS
# =====================================================================
class Address(BaseModel):
    city: CleanCapitalizedStr
    country: str = Field(default="India", description="Country name")
    # Regex pattern validation (6-digit Indian PIN code)
    pincode: str = Field(..., pattern=r"^\d{6}$", examples=["421501"])


# =====================================================================
# 3. DISCRIMINATED UNIONS (POLYMORPHISM)
# =====================================================================
class CreditCardPayment(BaseModel):
    method: Literal["credit_card"]
    card_number: str = Field(..., min_length=16, max_length=16)
    expiry_date: str = Field(..., pattern=r"^(0[1-9]|1[0-2])\/\d{2}$")


class UPIPayment(BaseModel):
    method: Literal["upi"]
    upi_id: str = Field(..., pattern=r"^[\w.-]+@[\w.-]+$")


# Pydantic inspects the 'method' field first to pick the exact model!
PaymentMethod = Annotated[
    Union[CreditCardPayment, UPIPayment], Field(discriminator="method")
]


# =====================================================================
# 4. MAIN MODEL: VALIDATORS, COMPUTED FIELDS, SECRETS & CONFIG
# =====================================================================
class UserCreate(BaseModel):
    # Model Configuration (Pydantic v2 style)
    model_config = ConfigDict(
        str_strip_whitespace=True,  # Automatically strip whitespace from all strings
        extra="forbid",  # Reject requests containing undefined fields
        populate_by_name=True,  # Allow populating fields by alias or field name
    )

    # Dynamic default factory
    user_id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Standard & Specialized Types
    name: CleanCapitalizedStr
    age: int = Field(..., gt=17, le=120, description="User must be 18 or older")
    email: EmailStr
    website: Optional[HttpUrl] = None

    # SecretStr masks the value in logs/prints (shows '**********')
    password: SecretStr = Field(..., min_length=8)
    confirm_password: SecretStr

    # Field Aliasing (Accepts 'accountRole' in JSON, maps to 'role' in Python)
    role: RoleEnum = Field(default=RoleEnum.USER, alias="accountRole")

    # Collections & Nested Models
    tags: List[str] = Field(default_factory=list, max_length=5)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    address: Address
    payment: PaymentMethod

    # --- A. Field-Level Validator ---
    @field_validator("email")
    @classmethod
    def block_disposable_emails(cls, value: str) -> str:
        if value.endswith("@tempmail.com"):
            raise ValueError("Disposable email addresses are not allowed.")
        return value.lower()

    # --- B. Model-Level Validator (Cross-field validation) ---
    @model_validator(mode="after")
    def verify_passwords_match(self) -> "UserCreate":
        pw1 = self.password.get_secret_value()
        pw2 = self.confirm_password.get_secret_value()
        if pw1 != pw2:
            raise ValueError("Passwords do not match!")
        return self

    # --- C. Computed Field (Dynamically calculated & included in serialization) ---
    @computed_field
    @property
    def is_senior(self) -> bool:
        return self.age >= 60

    @computed_field
    @property
    def summary(self) -> str:
        return f"{self.name} ({self.role.value}) from {self.address.city}"


# =====================================================================
# 5. RESPONSE MODEL (DATA FILTERING / HIDING SENSITIVE FIELDS)
# =====================================================================
class UserResponse(BaseModel):
    user_id: UUID
    name: str
    email: EmailStr
    role: RoleEnum
    is_senior: bool
    summary: str
    created_at: datetime


# =====================================================================
# 6. FASTAPI ENDPOINTS
# =====================================================================
@app.post("/create-user", response_model=UserResponse)
def create_user(user: UserCreate):
    """
    Accepts a rich UserCreate payload, validates all rules,
    and returns a filtered UserResponse (stripping out passwords and payment info).
    """
    # Example of accessing secret value safely in backend logic
    raw_password = user.password.get_secret_value()
    print(f"Debug: Safe representation -> {user.password}")  # Prints **********

    # Example of converting Pydantic model to dict or JSON
    user_dict = user.model_dump(exclude={"password", "confirm_password"})
    print("Serialized Dict:", user_dict)

    # FastAPI automatically filters 'user' to match 'UserResponse'
    return user


@app.post("/parse-raw-json")
def parse_raw_json_example():
    """
    Demonstrates Pydantic's built-in JSON parsing without an HTTP request body.
    """
    raw_json = """
    {
        "name": "  alice ",
        "age": 65,
        "email": "Alice@Example.com",
        "password": "supersecretpassword",
        "confirm_password": "supersecretpassword",
        "accountRole": "admin",
        "address": {
            "city": "mumbai",
            "pincode": "400001"
        },
        "payment": {
            "method": "upi",
            "upi_id": "alice@okaxis"
        }
    }
    """
    # model_validate_json parses and validates raw JSON strings directly
    validated_user = UserCreate.model_validate_json(raw_json)
    return {
        "parsed_summary": validated_user.summary,
        "is_senior": validated_user.is_senior,
        "json_output": validated_user.model_dump(mode="json", exclude={"password", "confirm_password"}),
    }