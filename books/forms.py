
from django import forms
from .models import Book, ReadingGoal, ReadingActivity, UserProfile

class BookForm(forms.ModelForm):

    class Meta:
        model = Book
        fields = [
            'title',
            'author',
            'genre',
            'description',
            'status',
            'rating',
            'cover',
            'total_pages',
            'pages_read',
            'is_favorite',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Enter book title'
            }),

            'author': forms.TextInput(attrs={
                'placeholder': 'Enter author name'
            }),

            'genre': forms.TextInput(attrs={
                'placeholder': 'e.g. Thriller, Romance, Fantasy'
            }),

            'description': forms.Textarea(attrs={
                'placeholder': 'Write about this book...',
                'rows': 4
            }),

            'rating': forms.NumberInput(attrs={
                'placeholder': 'Rate from 0 to 5',
                'min': '0',
                'max': '5',
                'step': '0.1'
            }),

            'total_pages': forms.NumberInput(attrs={
                'placeholder': 'Total number of pages',
                'min': '0'
            }),

            'pages_read': forms.NumberInput(attrs={
                'placeholder': 'Pages already read',
                'min': '0'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        total_pages = cleaned_data.get('total_pages', 0)
        pages_read = cleaned_data.get('pages_read', 0)
        status = cleaned_data.get('status')

        if total_pages is not None and pages_read is not None:
            if pages_read > total_pages:
                self.add_error(
                    'pages_read',
                    'Pages read cannot exceed total pages.'
                )

        if status == 'Completed' and total_pages and pages_read != total_pages:
            self.add_error(
                'pages_read',
                'A completed book must have all its pages read.'
            )

        return cleaned_data


class ReadingGoalForm(forms.ModelForm):

    class Meta:
        model = ReadingGoal
        fields = ['target_books']
        widgets = {
            'target_books': forms.NumberInput(attrs={
                'min': '1',
                'placeholder': 'Example: 24'
            })
        }



class ReadingActivityForm(forms.ModelForm):

    class Meta:
        model = ReadingActivity
        fields = ['book', 'pages_read']

        widgets = {
            'book': forms.Select(),
            'pages_read': forms.NumberInput(attrs={
                'min': 1,
                'placeholder': 'Pages read today'
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            self.fields['book'].queryset = Book.objects.filter(
                user=self.user,
                status='Reading'
            )

    def clean(self):
        cleaned_data = super().clean()
        book = cleaned_data.get('book')
        pages_read = cleaned_data.get('pages_read')

        if book and pages_read:
            if book.pages_read + pages_read > book.total_pages:
                self.add_error(
                    'pages_read',
                    'Pages read cannot exceed the total pages of this book.'
                )

        return cleaned_data

class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['avatar']