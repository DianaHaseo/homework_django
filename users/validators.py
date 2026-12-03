from django.contrib.auth.password_validation import (
    CommonPasswordValidator,
    MinimumLengthValidator,
    NumericPasswordValidator,
    UserAttributeSimilarityValidator,
)


class RussianUserAttributeSimilarityValidator(UserAttributeSimilarityValidator):

    def get_help_text(self):
        return (
            "Пароль не должен быть слишком похож на вашу "
            "личную информацию."
        )

    def get_error_message(self):
        return "Пароль слишком похож на вашу личную информацию."


class RussianMinimumLengthValidator(MinimumLengthValidator):

    def get_help_text(self):
        return (
            f"Пароль должен содержать не менее "
            f"{self.min_length} символов."
        )

    def get_error_message(self):
        return (
            f"Пароль слишком короткий. Минимальная длина — "
            f"{self.min_length} символов."
        )


class RussianCommonPasswordValidator(CommonPasswordValidator):

    def get_help_text(self):
        return (
            "Пароль не должен быть слишком распространённым."
        )

    def get_error_message(self):
        return (
            "Этот пароль слишком распространённый. "
            "Придумайте более надёжный пароль."
        )


class RussianNumericPasswordValidator(NumericPasswordValidator):

    def get_help_text(self):
        return "Пароль не должен состоять только из цифр."

    def get_error_message(self):
        return "Пароль не может состоять только из цифр."
