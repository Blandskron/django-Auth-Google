# views.py
import os
from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth import login as django_login, logout as django_logout, get_user_model
from django.contrib.auth.decorators import login_required
from authlib.integrations.django_client import OAuth

# PERMITE HTTP EN DESARROLLO LOCAL (Clave para evitar que Authlib bloquee el token)
os.environ['AUTHLIB_INSECURE_TRANSPORT'] = '1'

User = get_user_model()
oauth = OAuth()

oauth.register(
    name='google',
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

# --- VISTAS DE INTERFAZ (UI) ---

def login_page(request):
    # Si el usuario ya está logueado, lo mandamos directo al dashboard
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'login.html')

@login_required
def dashboard_page(request):
    # Esta vista está protegida, solo usuarios autenticados llegan aquí
    return render(request, 'dashboard.html')

def logout_view(request):
    django_logout(request)
    return redirect('login_page')

# --- VISTAS DE AUTENTICACIÓN DE GOOGLE ---

def login_with_google(request):
    redirect_uri = request.build_absolute_uri(reverse('google_auth_callback'))
    return oauth.google.authorize_redirect(request, redirect_uri)

def google_auth_callback(request):
    try:
        token = oauth.google.authorize_access_token(request)
    except Exception as e:
        # Imprimimos el error exacto en la terminal de Django
        print(f"🚨 ERROR AL OBTENER TOKEN DE GOOGLE: {e}") 
        return redirect('login_page')

    user_info = token.get('userinfo')

    if user_info:
        email = user_info.get('email')
        first_name = user_info.get('given_name', '')
        last_name = user_info.get('family_name', '')
        
        print(f"✅ DATOS RECIBIDOS CORRECTAMENTE: {email}")

        # Buscamos o creamos al usuario
        user, created = User.objects.get_or_create(
            username=email,
            defaults={
                'email': email,
                'first_name': first_name,
                'last_name': last_name,
            }
        )

        # Iniciamos la sesión
        django_login(request, user)
        return redirect('dashboard') 
    
    print("🚨 ERROR: Google no devolvió la información del usuario (user_info vacía).")
    return redirect('login_page')