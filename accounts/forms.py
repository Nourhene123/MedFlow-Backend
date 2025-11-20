from django import forms

from .models import User
from .services import create_typed_user
from clinique.models import Clinique


class SimpleUserCreationForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"placeholder": "Mot de passe"}),
        min_length=6,
        label="Password",
    )

    class Meta:
        model = User
        fields = [
            "email",
            "firstname",
            "lastname",
            "user_type",
            "clinique",
        ]
        widgets = {
            "email": forms.EmailInput(attrs={"placeholder": "email@example.com"}),
            "firstname": forms.TextInput(attrs={"placeholder": "Prénom"}),
            "lastname": forms.TextInput(attrs={"placeholder": "Nom"}),
            "user_type": forms.Select(),
            "clinique": forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["clinique"].queryset = Clinique.objects.all()
        self.fields["clinique"].required = False

    def save(self, commit=True):
        # Delegate to our central service so the correct subclass is created
        password = self.cleaned_data.get("password")
        data = {k: v for k, v in self.cleaned_data.items() if k in self.Meta.fields}
        if not data.get("user_type"):
            raise forms.ValidationError("Le type d'utilisateur est requis.")
        if commit:
            return create_typed_user(password=password, **data)
        # For commit=False (rare in forms), return an unsaved base User instance
        user = User(**data)
        if password:
            user.set_password(password)
        return user
