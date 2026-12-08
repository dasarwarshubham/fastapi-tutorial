# Pydantic Mastery with FastAPI

This project demonstrates almost every major feature of **Pydantic v2** integrated into a single **FastAPI** application (`main.py`).

## Prerequisites & Setup (Windows CMD)

1. **Create and activate a virtual environment:**

   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```

2. **Install dependencies** (note the `[email]` extra required for `EmailStr`):

   ```cmd
   pip install "fastapi[standard]" "pydantic[email]"
   ```

3. **Run the application:**

   ```cmd
   fastapi dev main.py
   ```

4. **Open Interactive Docs:**
   Visit `http://127.0.0.1:8000/docs` in your browser to test the endpoints visually.

---

## Pydantic Features Covered in `main.py`

### 1. Field Constraints (`Field`)

Used to enforce metadata and validation rules directly on model attributes:

- **Numeric bounds:** `gt=17` (greater than 17), `le=120` (less than or equal to 120).
- **String lengths:** `min_length=2`, `max_length=50`.
- **Regex Patterns:** `pattern=r"^\d{6}$"` ensures a strict 6-digit PIN code.
- **Dynamic Defaults:** `default_factory=uuid4` and `default_factory=datetime.utcnow` generate fresh values per request.

### 2. Specialized Types

Pydantic validates complex formats out of the box:

- `EmailStr`: Validates email syntax.
- `HttpUrl`: Validates URLs and parses scheme/host.
- `UUID`: Validates UUID strings and converts them into Python `uuid.UUID` objects.
- `SecretStr`: Masks sensitive strings (`**********`) in logs and tracebacks. Call `.get_secret_value()` to retrieve the plain text.

### 3. Custom Reusable Types (`Annotated`)

By combining Python's `Annotated` with `BeforeValidator` and `AfterValidator`, you can build reusable custom types (like `CleanCapitalizedStr`) that run transformations _before_ standard validation and custom checks _after_ standard validation.

### 4. Validators (`@field_validator` & `@model_validator`)

- **`@field_validator`:** Validates a single field (e.g., blocking `@tempmail.com` domains and normalizing emails to lowercase).
- **`@model_validator(mode="after")`:** Validates relationships _across multiple fields_ after individual fields have been validated (e.g., ensuring `password` and `confirm_password` match).

### 5. Discriminated Unions (Polymorphism)

Using `Union[CreditCardPayment, UPIPayment]` with `Field(discriminator="method")`, Pydantic inspects the `method` key first and validates against the matching schema—giving faster performance and cleaner error messages.

### 6. Computed Fields (`@computed_field`)

Allows you to define `@property` methods (like `is_senior` and `summary`) that are dynamically calculated and automatically included when the model is serialized to JSON.

### 7. Model Configuration (`ConfigDict`)

- `extra="forbid"`: Raises a validation error if a client sends unexpected JSON keys.
- `str_strip_whitespace=True`: Automatically trims leading/trailing spaces from string inputs.
- `populate_by_name=True`: Allows fields with an `alias` (like `accountRole`) to be populated using either the alias or the Python attribute name (`role`).

### 8. Response Filtering (`response_model`)

Passing `UserCreate` into `response_model=UserResponse` automatically strips sensitive fields (`password`, `payment`) before sending the HTTP response back to the client.

---

## Example JSON Payloads for Testing (`POST /create-user`)

### Valid Request (UPI Payment)

```json
{
  "name": "  rahul sharma ",
  "age": 28,
  "email": "Rahul@Example.com",
  "website": "https://rahul.dev",
  "password": "MySecretPassword123",
  "confirm_password": "MySecretPassword123",
  "accountRole": "moderator",
  "tags": ["python", "fastapi"],
  "metadata": {
    "signup_source": "mobile_app"
  },
  "address": {
    "city": "pune",
    "country": "India",
    "pincode": "411001"
  },
  "payment": {
    "method": "upi",
    "upi_id": "rahul@upi"
  }
}
```

### Valid Request (Credit Card Payment)

Swap the `"payment"` block with:

```json
  "payment": {
    "method": "credit_card",
    "card_number": "1234567812345678",
    "expiry_date": "09/29"
  }
```

### Triggering Validation Errors (Try These!)

1. **Password Mismatch:** Change `confirm_password` to something different to see `@model_validator` trigger a `422 Unprocessable Entity` error.
2. **Extra Fields:** Add `"is_hacked": true` anywhere in the JSON to see `extra="forbid"` reject the payload.
3. **Disposable Email:** Use `"test@tempmail.com"` to trigger the `@field_validator`.
4. **Invalid PIN Code:** Change `pincode` to `"123"` to trigger the regex constraint.
