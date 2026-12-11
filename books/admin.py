
from django.contrib import admin
from .models import Book, ReadingGoal


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'author',
        'genre',
        'status',
        'pages_read',
        'total_pages',
        'user'
    )

    list_filter = ('status', 'genre')
    search_fields = ('title', 'author')


@admin.register(ReadingGoal)
class ReadingGoalAdmin(admin.ModelAdmin):
    list_display = ('user', 'year', 'target_books')
    list_filter = ('year',)
