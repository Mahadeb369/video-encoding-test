from django.urls import path
from .views import test_stream_auth, test_player

urlpatterns = [
    path("", test_player, name="test_player"),
    path("auth/test/<slug:video_id>/", test_stream_auth, name="test_stream_auth"),
]