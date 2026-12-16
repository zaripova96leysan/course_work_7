from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from .models import Habit
from django.core.exceptions import ValidationError


class HabitModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass123')

    def test_create_habit_valid(self):
        """Создание корректной привычки"""
        habit = Habit.objects.create(
            user=self.user,
            place='Дом',
            time='12:00:00',
            action='Пить воду',
            duration=60,
            periodicity=1,
        )
        self.assertEqual(habit.action, 'Пить воду')
        self.assertEqual(habit.user, self.user)

    def test_validation_reward_and_related(self):
        """Нельзя одновременно вознаграждение и связанную привычку"""
        pleasant = Habit.objects.create(
            user=self.user, place='Дом', time='12:00:00',
            action='Принять ванну', is_pleasant=True, duration=60, periodicity=1
        )
        habit = Habit(
            user=self.user, place='Дом', time='12:00:00',
            action='Зарядка', reward='Шоколадка', related_habit=pleasant,
            duration=60, periodicity=1
        )
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_validation_duration(self):
        """Время выполнения не больше 120 секунд"""
        habit = Habit(
            user=self.user, place='Дом', time='12:00:00',
            action='Зарядка', duration=121, periodicity=1
        )
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_validation_related_pleasant(self):
        """Связанная привычка должна быть приятной"""
        not_pleasant = Habit.objects.create(
            user=self.user, place='Дом', time='12:00:00',
            action='Зарядка', is_pleasant=False, duration=60, periodicity=1
        )
        habit = Habit(
            user=self.user, place='Дом', time='12:00:00',
            action='Чтение', related_habit=not_pleasant, duration=60, periodicity=1
        )
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_validation_pleasant_no_reward(self):
        """У приятной привычки не может быть вознаграждения"""
        habit = Habit(
            user=self.user, place='Дом', time='12:00:00',
            action='Ванна', is_pleasant=True, reward='Торт', duration=60, periodicity=1
        )
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_validation_periodicity(self):
        """Периодичность от 1 до 7 дней"""
        habit = Habit(
            user=self.user, place='Дом', time='12:00:00',
            action='Зарядка', duration=60, periodicity=8
        )
        with self.assertRaises(ValidationError):
            habit.full_clean()


class HabitAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user1 = User.objects.create_user(username='user1', password='pass123')
        self.user2 = User.objects.create_user(username='user2', password='pass123')
        self.habit1 = Habit.objects.create(
            user=self.user1, place='Дом', time='12:00:00',
            action='Зарядка', duration=60, periodicity=1
        )
        self.habit2 = Habit.objects.create(
            user=self.user2, place='Офис', time='14:00:00',
            action='Пить воду', duration=60, periodicity=1
        )

    def test_list_habits_only_own(self):
        """Пользователь видит только свои привычки"""
        self.client.force_authenticate(user=self.user1)
        response = self.client.get('/api/habits/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['action'], 'Зарядка')

    def test_create_habit(self):
        """Создание привычки через API"""
        self.client.force_authenticate(user=self.user1)
        data = {
            'place': 'Парк', 'time': '18:00:00', 'action': 'Бег',
            'duration': 60, 'periodicity': 1
        }
        response = self.client.post('/api/habits/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user'], self.user1.id)

    def test_public_habits(self):
        """Публичные привычки видны всем"""
        self.habit1.is_public = True
        self.habit1.save()
        self.client.force_authenticate(user=self.user2)
        response = self.client.get('/api/public-habits/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
