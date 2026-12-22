from rest_framework.routers import DefaultRouter
from .views import HabitViewSet, PublicHabitList

router = DefaultRouter()
router.register(r'habits', HabitViewSet, basename='habit')
router.register(r'public-habits', PublicHabitList, basename='public-habit')

urlpatterns = router.urls