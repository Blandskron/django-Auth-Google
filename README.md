# 🔐 Integración de Autenticación con Google (OAuth 2.0) en Django 6

Este proyecto utiliza **Authlib** para gestionar el inicio de sesión con Google. Se eligió Authlib sobre opciones tradicionales (como `django-allauth`) debido a su ligereza, modularidad y excelente compatibilidad con las versiones más recientes de Django.

## 🚀 Requisitos Previos

* Python 3.x
* Django 6.x
* Proyecto configurado en [Google Cloud Console](https://console.cloud.google.com/) con la API de Google+ / Google Identity habilitada.

## 📦 1. Instalación

Instala la librería principal y las dependencias de red en tu entorno virtual:

```bash
pip install Authlib requests

```

## ⚙️ 2. Configuración en Google Cloud Console

1. Ve a **API y servicios** > **Credenciales**.
2. Crea o edita un **ID de cliente de OAuth 2.0** para Aplicación Web.
3. **Orígenes autorizados de JavaScript:**
* `http://127.0.0.1:8000`
* `http://localhost:8000`


4. **URIs de redireccionamiento autorizados (CRÍTICO):**
* `http://127.0.0.1:8000/auth/google/callback/`
* `http://localhost:8000/auth/google/callback/`
*(Nota: Asegúrate de incluir la barra `/` final para evitar el Error 400).*



## 🛠️ 3. Configuración del Proyecto (Django)

### `settings.py`

Agrega las credenciales de Google y define las rutas de redirección.
*⚠️ Advertencia de Seguridad: Nunca subas el `client_secret` en texto plano a tu repositorio. Usa variables de entorno.*

```python
# settings.py

AUTHLIB_OAUTH_CLIENTS = {
    'google': {
        # Asegúrate de incluir el sufijo .apps.googleusercontent.com
        'client_id': 'TU_CLIENT_ID_COMPLETO.apps.googleusercontent.com', 
        'client_secret': 'TU_CLIENT_SECRET',
    }
}

# Redirecciones de Django
LOGIN_URL = 'login_page'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login_page'

```

### `urls.py`

Mapea las rutas de la interfaz y los endpoints de autenticación:

```python
# urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Interfaz de usuario
    path('', views.dashboard_page, name='dashboard'),
    path('login/', views.login_page, name='login_page'),
    path('logout/', views.logout_view, name='logout'),
    
    # Endpoints de Authlib
    path('login/google/', views.login_with_google, name='login_with_google'),
    path('auth/google/callback/', views.google_auth_callback, name='google_auth_callback'),
]

```

### `views.py`

Implementación completa con manejo de errores y soporte para desarrollo local:

```python
# views.py
import os
from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth import login as django_login, logout as django_logout, get_user_model
from django.contrib.auth.decorators import login_required
from authlib.integrations.django_client import OAuth

# Habilitar HTTP para desarrollo local (eliminar o cambiar a '0' en producción)
os.environ['AUTHLIB_INSECURE_TRANSPORT'] = '1'

User = get_user_model()
oauth = OAuth()

oauth.register(
    name='google',
    server_metadata_url='[https://accounts.google.com/.well-known/openid-configuration](https://accounts.google.com/.well-known/openid-configuration)',
    client_kwargs={'scope': 'openid email profile'}
)

def login_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'login.html')

@login_required
def dashboard_page(request):
    return render(request, 'dashboard.html')

def logout_view(request):
    django_logout(request)
    return redirect('login_page')

def login_with_google(request):
    redirect_uri = request.build_absolute_uri(reverse('google_auth_callback'))
    return oauth.google.authorize_redirect(request, redirect_uri)

def google_auth_callback(request):
    try:
        token = oauth.google.authorize_access_token(request)
    except Exception as e:
        print(f"🚨 ERROR OAUTH: {e}") 
        return redirect('login_page')

    user_info = token.get('userinfo')

    if user_info:
        email = user_info.get('email')
        
        user, created = User.objects.get_or_create(
            username=email,
            defaults={
                'email': email,
                'first_name': user_info.get('given_name', ''),
                'last_name': user_info.get('family_name', ''),
            }
        )
        django_login(request, user)
        return redirect('dashboard') 
    
    return redirect('login_page')

```

## 🐛 Resolución de Errores Frecuentes (Troubleshooting)

1. **`Error 400: redirect_uri_mismatch`:**
* **Causa:** La URL desde la que Django hace la petición no coincide exactamente con las registradas en Google Cloud.
* **Solución:** Revisa las "URIs de redireccionamiento autorizados" en GCP. Asegúrate de incluir la barra final (`/`) y de usar el mismo dominio base (`127.0.0.1` vs `localhost`).


2. **`🚨 ERROR OAUTH: invalid_claim: Invalid claim 'azp'`:**
* **Causa:** El `client_id` registrado en `settings.py` no coincide con el que espera Google. Generalmente falta el sufijo final.
* **Solución:** Asegúrate de que el ID termine estrictamente en `.apps.googleusercontent.com` y de que no haya espacios en blanco en la cadena.


3. **El login entra en un bucle infinito de redirecciones al callback:**
* **Causa:** Authlib bloquea la petición por no usar HTTPS en local.
* **Solución:** Asegúrate de tener `os.environ['AUTHLIB_INSECURE_TRANSPORT'] = '1'` en tu archivo de vistas mientras estés en desarrollo.
