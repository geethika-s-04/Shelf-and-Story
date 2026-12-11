
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class Book(models.Model):

    STATUS_CHOICES = [
        ('Want to Read', 'Want to Read'),
        ('Reading', 'Reading'),
        ('Completed', 'Completed'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='books')
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    genre = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default='Want to Read')
    rating = models.DecimalField(max_digits=2,decimal_places=1,null=True,blank=True,validators=[MinValueValidator(0),MaxValueValidator(5)])
    cover = models.ImageField(upload_to='book_covers/',blank=True,null=True)
    total_pages = models.PositiveIntegerField(default=0)
    pages_read = models.PositiveIntegerField(default=0)
    date_added = models.DateTimeField(auto_now_add=True)
    completed_on = models.DateField(null=True, blank=True)
    is_favorite = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if self.status == 'Completed':
            if not self.completed_on:
                self.completed_on = timezone.localdate()
            if self.total_pages:
                self.pages_read = self.total_pages
        else:
            self.completed_on = None

        super().save(*args, **kwargs)

    @property
    def progress_percentage(self):
        if self.total_pages == 0:
            return 0

        return min(
            100,
            round((self.pages_read / self.total_pages) * 100)
        )

    def __str__(self):
        return self.title


class ReadingGoal(models.Model):

    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='reading_goals')
    year = models.PositiveIntegerField(default=timezone.localdate().year)
    target_books = models.PositiveIntegerField(default=24)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'year'],
                name='unique_user_reading_goal_per_year'
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.year} Reading Goal"

    

class ReadingActivity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='reading_activities')
    book = models.ForeignKey(Book,on_delete=models.CASCADE,related_name='reading_activities',null=True,blank=True)
    date = models.DateField(default=timezone.localdate)
    pages_read = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(fields=['user', 'book', 'date'],
                name='unique_user_book_activity_per_day'
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.book} - {self.pages_read} pages"



class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    avatar = models.ImageField(
        upload_to='profile_pictures/',
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.user.username}'s Profile"
