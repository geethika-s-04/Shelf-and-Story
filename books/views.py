
import calendar
from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.db.models import Q, Sum
from django.utils import timezone

from .models import Book, ReadingGoal, ReadingActivity,UserProfile
from .forms import BookForm, ReadingGoalForm, ReadingActivityForm,ProfileForm


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()

    return render(request, 'register.html', {'form': form})


def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
    else:
        form = AuthenticationForm()

    return render(request, 'login.html', {'form': form})


@login_required(login_url='login')
def user_logout(request):
    if request.method == 'POST':
        logout(request)
        return redirect('login')

    return redirect('dashboard')


@login_required(login_url='login')
def dashboard(request):
    books = Book.objects.filter(user=request.user)

    current_year = timezone.localdate().year

    completed_this_year = books.filter(
        status='Completed',
        completed_on__year=current_year
    ).count()

    pages_read = sum(
        books.filter(status='Reading').values_list('pages_read', flat=True)
    )

    pages_completed = sum(
        books.filter(status='Completed').values_list('pages_read', flat=True)
    )

    total_pages = sum(
        books.filter(
            status__in=['Reading', 'Completed']
        ).values_list('total_pages', flat=True)
    )

    total_pages_read = pages_read + pages_completed

    pages_percentage = (
        min(100, round((total_pages_read / total_pages) * 100))
        if total_pages else 0
    )

    goal, created = ReadingGoal.objects.get_or_create(
        user=request.user,
        year=current_year,
        defaults={'target_books': 24}
    )

    goal_percentage = (
        min(100, round((completed_this_year / goal.target_books) * 100))
        if goal.target_books else 0
    )

    context = {
        'total_books': books.count(),
        'reading_count': books.filter(status='Reading').count(),
        'completed_count': books.filter(status='Completed').count(),
        'recent_books': books.order_by('-date_added')[:4],
        'goal': goal,
        'completed_this_year': completed_this_year,
        'goal_percentage': goal_percentage,
        'pages_read': total_pages_read,
        'total_pages': total_pages,
        'pages_percentage': pages_percentage,
        'current_year': current_year,
    }

    return render(request, 'dashboard.html', context)


@login_required(login_url='login')
def book_list(request):
    books = Book.objects.filter(user=request.user)

    if request.GET.get('favorites') == '1':
        books = books.filter(is_favorite=True)

    search_query = request.GET.get('search', '')
    selected_status = request.GET.get('status', '')

    if search_query:
        books = books.filter(
            Q(title__icontains=search_query) |
            Q(author__icontains=search_query)
        )

    if selected_status:
        books = books.filter(status=selected_status)

    context = {
        'books': books.order_by('-date_added'),
        'search_query': search_query,
        'selected_status': selected_status,
        'status_choices': Book.STATUS_CHOICES,
    }

    return render(request, 'library.html', context)


@login_required(login_url='login')
def book_add(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)

        if form.is_valid():
            book = form.save(commit=False)
            book.user = request.user
            book.save()
            return redirect('book_list')
    else:
        form = BookForm()

    return render(request, 'add_book.html', {'form': form})


@login_required(login_url='login')
def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk, user=request.user)

    return render(request, 'book_detail.html', {'book': book})


@login_required(login_url='login')
def book_edit(request, pk):
    book = get_object_or_404(Book, pk=pk, user=request.user)

    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)

        if form.is_valid():
            form.save()
            return redirect('book_detail', pk=book.pk)
    else:
        form = BookForm(instance=book)

    return render(
        request,
        'edit_book.html',
        {'form': form, 'book': book}
    )


@login_required(login_url='login')
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk, user=request.user)

    if request.method == 'POST':
        book.delete()
        return redirect('book_list')

    return render(request, 'delete_book.html', {'book': book})


@login_required(login_url='login')
def reading_goal(request):
    current_year = timezone.localdate().year

    goal, created = ReadingGoal.objects.get_or_create(
        user=request.user,
        year=current_year,
        defaults={'target_books': 24}
    )

    if request.method == 'POST':
        form = ReadingGoalForm(request.POST, instance=goal)

        if form.is_valid():
            form.save()
            return redirect('dashboard')
    else:
        form = ReadingGoalForm(instance=goal)

    return render(
        request,
        'reading_goal.html',
        {'form': form, 'goal': goal, 'current_year': current_year}
    )


@login_required(login_url='login')
def reading_activity(request):
    today = timezone.localdate()

    # Save daily reading activity
    if request.method == 'POST':
        form = ReadingActivityForm(request.POST, user=request.user)

        if form.is_valid():
            book = form.cleaned_data['book']
            pages = form.cleaned_data['pages_read']

            activity, created = ReadingActivity.objects.get_or_create(
                user=request.user,
                book=book,
                date=today,
                defaults={'pages_read': 0}
            )

            activity.pages_read += pages
            activity.save()

            book.pages_read += pages

            if book.total_pages > 0 and book.pages_read >= book.total_pages:
                book.pages_read = book.total_pages
                book.status = 'Completed'

            book.save()

            return redirect('reading_activity')

    else:
        form = ReadingActivityForm(user=request.user)

    activities = ReadingActivity.objects.filter(user=request.user)

    # Reading history
    reading_history = activities.select_related('book').order_by('-date')[:20]

    # READING INSIGHTS
    total_pages_read = activities.aggregate(
        total=Sum('pages_read')
    )['total'] or 0

    active_reading_days = activities.filter(
        pages_read__gt=0
    ).values('date').distinct().count()

    average_pages_per_day = (
        round(total_pages_read / active_reading_days)
        if active_reading_days else 0
    )

    # Most-read genre based on tracked reading activity
    most_read_genre = (
        activities.filter(
            book__isnull=False
        )
        .exclude(book__genre__isnull=True)
        .exclude(book__genre='')
        .values('book__genre')
        .annotate(total_pages=Sum('pages_read'))
        .order_by('-total_pages')
        .first()
    )

    # Highest-rated book
    top_rated_book = Book.objects.filter(
        user=request.user,
        rating__gt=0
    ).order_by('-rating', 'title').first()

    # Total completed books
    total_books_completed = Book.objects.filter(
        user=request.user,
        status='Completed'
    ).count()

    # Monthly reading statistics
    monthly_stats = []

    for i in range(5, -1, -1):
        month_index = today.year * 12 + today.month - 1 - i
        year = month_index // 12
        month = month_index % 12 + 1

        pages = activities.filter(
            date__year=year,
            date__month=month
        ).aggregate(total=Sum('pages_read'))['total'] or 0

        completed = Book.objects.filter(
            user=request.user,
            status='Completed',
            completed_on__year=year,
            completed_on__month=month
        ).count()

        monthly_stats.append({
            'month': date(year, month, 1).strftime('%b %Y'),
            'pages': pages,
            'completed': completed,
        })

    most_productive_month = (
        max(monthly_stats, key=lambda item: item['pages'])
        if any(item['pages'] > 0 for item in monthly_stats)
        else None
    )

    max_monthly_pages = max(
        (item['pages'] for item in monthly_stats),
        default=0
    )

    # Calculate reading streaks
    dates = set(
        activities.filter(pages_read__gt=0)
        .values_list('date', flat=True)
    )

    current_streak = 0
    check_date = today

    while check_date in dates:
        current_streak += 1
        check_date -= timezone.timedelta(days=1)

    longest_streak = 0
    streak = 0
    previous_date = None

    for activity_date in sorted(dates):
        if (
            previous_date
            and activity_date == previous_date + timezone.timedelta(days=1)
        ):
            streak += 1
        else:
            streak = 1

        longest_streak = max(longest_streak, streak)
        previous_date = activity_date

    # Weekly reading activity
    weekly_activities = []

    for i in range(6, -1, -1):
        day = today - timezone.timedelta(days=i)

        day_pages = activities.filter(
            date=day
        ).aggregate(total=Sum('pages_read'))['total'] or 0

        weekly_activities.append({
            'date': day,
            'day': day.strftime('%a'),
            'pages': day_pages
        })

    # READING ACHIEVEMENTS
    achievements = [
        {
            'title': 'First Milestone',
            'description': 'Read your first 100 pages.',
            'icon': '📖',
            'unlocked': total_pages_read >= 100,
        },
        {
            'title': 'Bookworm',
            'description': 'Read 500 pages.',
            'icon': '🐛',
            'unlocked': total_pages_read >= 500,
        },
        {
            'title': 'Reading Legend',
            'description': 'Read 1,000 pages.',
            'icon': '👑',
            'unlocked': total_pages_read >= 1000,
        },
        {
            'title': 'Consistency Starter',
            'description': 'Build a 3-day reading streak.',
            'icon': '🔥',
            'unlocked': longest_streak >= 3,
        },
        {
            'title': 'Unstoppable Reader',
            'description': 'Build a 7-day reading streak.',
            'icon': '⚡',
            'unlocked': longest_streak >= 7,
        },
        {
            'title': 'Reading Champion',
            'description': 'Build a 30-day reading streak.',
            'icon': '🏆',
            'unlocked': longest_streak >= 30,
        },
        {
            'title': 'The Beginning',
            'description': 'Complete your first book.',
            'icon': '🌟',
            'unlocked': total_books_completed >= 1,
        },
        {
            'title': 'Story Collector',
            'description': 'Complete 5 books.',
            'icon': '🎓',
            'unlocked': total_books_completed >= 5,
        },
    ]

    # Detect newly unlocked achievements
    unlocked_titles = [
        achievement['title']
        for achievement in achievements
        if achievement['unlocked']
    ]

    if 'unlocked_achievements' not in request.session:
        # First visit: save existing achievements without showing popups
        request.session['unlocked_achievements'] = unlocked_titles
        newly_unlocked = None

    else:
        previous_unlocked = request.session['unlocked_achievements']

        new_achievements = [
            title for title in unlocked_titles
            if title not in previous_unlocked
        ]

        newly_unlocked = ', '.join(new_achievements) if new_achievements else None

        request.session['unlocked_achievements'] = unlocked_titles

    # Reading calendar
    try:
        calendar_year = int(request.GET.get('year', today.year))
        calendar_month = int(request.GET.get('month', today.month))
    except (ValueError, TypeError):
        calendar_year = today.year
        calendar_month = today.month

    if calendar_month < 1 or calendar_month > 12:
        calendar_month = today.month
        calendar_year = today.year

    if calendar_year < 2000 or calendar_year > today.year + 1:
        calendar_year = today.year

    month_calendar = calendar.Calendar(firstweekday=6)
    calendar_days = []

    for week in month_calendar.monthdayscalendar(
        calendar_year, calendar_month
    ):
        week_data = []

        for day_number in week:
            if day_number == 0:
                week_data.append(None)
                continue

            current_date = date(
                calendar_year,
                calendar_month,
                day_number
            )

            day_pages = activities.filter(
                date=current_date
            ).aggregate(total=Sum('pages_read'))['total'] or 0

            week_data.append({
                'day': day_number,
                'pages': day_pages,
                'has_activity': day_pages > 0,
                'date': current_date,
            })

        calendar_days.append(week_data)

    # Previous and next month
    previous_month = calendar_month - 1
    previous_year = calendar_year

    if previous_month == 0:
        previous_month = 12
        previous_year -= 1

    next_month = calendar_month + 1
    next_year = calendar_year

    if next_month == 13:
        next_month = 1
        next_year += 1

    # Selected calendar date
    selected_date_string = request.GET.get('selected')

    try:
        selected_date = (
            date.fromisoformat(selected_date_string)
            if selected_date_string else None
        )
    except (ValueError, TypeError):
        selected_date = None

    selected_activities = []

    if (
        selected_date
        and selected_date.year == calendar_year
        and selected_date.month == calendar_month
    ):
        selected_activities = activities.filter(
            date=selected_date
        ).select_related('book')
    else:
        selected_date = None

    # Page context
    context = {
        'form': form,

        'current_streak': current_streak,
        'longest_streak': longest_streak,

        'weekly_activities': weekly_activities,
        'weekly_total': sum(
            item['pages'] for item in weekly_activities
        ),

        'reading_history': reading_history,

        # Reading insights
        'total_pages_read': total_pages_read,
        'active_reading_days': active_reading_days,
        'average_pages_per_day': average_pages_per_day,
        'most_read_genre': most_read_genre,
        'top_rated_book': top_rated_book,
        'total_books_completed': total_books_completed,

        # Achievements
        'achievements': achievements,
        'newly_unlocked': newly_unlocked,

        # Monthly statistics
        'monthly_stats': monthly_stats,
        'most_productive_month': most_productive_month,
        'max_monthly_pages': max_monthly_pages,

        # Calendar
        'calendar_days': calendar_days,
        'calendar_month_name': date(
            calendar_year, calendar_month, 1
        ).strftime('%B %Y'),
        'calendar_year': calendar_year,
        'calendar_month': calendar_month,
        'today': today,

        'previous_month': previous_month,
        'previous_year': previous_year,
        'next_month': next_month,
        'next_year': next_year,

        'selected_date': selected_date,
        'selected_activities': selected_activities,
    }

    return render(request, 'reading_activity.html', context)


@login_required(login_url='login')
def profile(request):

    user_profile, created = UserProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST':
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=user_profile
        )

        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = ProfileForm(instance=user_profile)

    books = Book.objects.filter(user=request.user)

    total_books = books.count()

    completed_books = books.filter(
        status='Completed'
    ).count()

    reading_books = books.filter(
        status='Reading'
    ).count()

    activities = ReadingActivity.objects.filter(
        user=request.user
    )

    total_pages = activities.aggregate(
        total=Sum('pages_read')
    )['total'] or 0

    favourite_genre = (
        activities.filter(book__isnull=False)
        .exclude(book__genre='')
        .values('book__genre')
        .annotate(total=Sum('pages_read'))
        .order_by('-total')
        .first()
    )

    # Current reading streak
    reading_dates = set(
        activities.filter(pages_read__gt=0)
        .values_list('date', flat=True)
    )

    today = timezone.localdate()
    check_date = today

    if check_date not in reading_dates:
        check_date -= timezone.timedelta(days=1)

    current_streak = 0

    while check_date in reading_dates:
        current_streak += 1
        check_date -= timezone.timedelta(days=1)

    context = {
        'form': form,
        'user_profile': user_profile,
        'total_books': total_books,
        'completed_books': completed_books,
        'reading_books': reading_books,
        'total_pages': total_pages,
        'favourite_genre': favourite_genre,
        'current_streak': current_streak,
    }

    return render(request, 'profile.html', context)