from django import forms
from django.contrib.auth.models import User
from .models import Coach, Player, Team

class Regform(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50)
    email = forms.EmailField()
    phone = forms.CharField(max_length=20, required=False)
    team = forms.ModelChoiceField(queryset=Team.objects.filter(coach__isnull=True), required=False, help_text="Select a team without a coach")

    class Meta:
        model = User
        fields = ['username', 'phone', 'password']

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("password") != cleaned_data.get("confirm_password"):
            raise forms.ValidationError("Passwords do not match")
        return cleaned_data
    
class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ['name', 'abbreviation', 'logo', 'team_colors']
        widgets = {
            'team_colors': forms.TextInput(attrs={'placeholder': 'e.g., Red/White'}),
        }
        
class PlayerForm(forms.ModelForm):
    class Meta:
        model = Player
        # We EXCLUDE 'team' because the coach shouldn't pick it manually
        fields = ['photo', 'first_name', 'last_name', 'jersey_number', 'position', 'height_feet']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == 'position':
                field.widget.attrs.update({'class': 'form-select'})
            else:
                field.widget.attrs.update({'class': 'form-control'})
            