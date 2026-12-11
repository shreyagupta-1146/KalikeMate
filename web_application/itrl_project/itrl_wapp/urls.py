from django.urls import path
from . import views

urlpatterns = [
    path('api/translate/', views.translate_algorithm, name='translate_algorithm'),
    path('api/translate-batch/', views.translate_batch, name='translate_batch'),
    path('api/translateError/', views.translate_error_message, name='translate_error_message'),
    path('api/activate-model/', views.activate_model, name='activate_model'),
    path('api/translateAbout/', views.translate_about, name='translate_about'),
    path('api/predict-quality/', views.predict_quality, name='predict_quality'),
    path('api/classify-error/', views.classify_error, name='classify_error'),
    path('api/explain-code/', views.explain_code, name='explain_code'),
]