from django.contrib.auth.password_validation import (
    CommonPasswordValidator,
    MinimumLengthValidator,
    NumericPasswordValidator,
    UserAttributeSimilarityValidator,
)


class RussianUserAttributeSimilarityValidator(UserAttributeSimilarityValidator):
    error_message = (
        "Пароль слишком похож на другую вашу личную информацию."
    )


class RussianMinimumLengthValidator(MinimumLengthValidator):
    error_message = "Пароль должен содержать не менее 8 символов."


class RussianCommonPasswordValidator(CommonPasswordValidator):
    error_message = (
        "Этот пароль слишком распространённый. "
        "Придумайте более надёжный пароль."
    )


class RussianNumericPasswordValidator(NumericPasswordValidator):
    error_message = "Пароль не может состоять только из цифр."