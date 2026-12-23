[app]

# Nombre de la app (lo que se ve en el celular)
title = Space Invaders

# Nombre del paquete (sin espacios, solo minúsculas/números/guion bajo)
package.name = spaceinvaders

# Dominio inverso (cambialo por el tuyo si querés publicar)
package.domain = org.tuNombre

# Carpeta del código fuente
source.dir = .

# Extensiones a incluir
source.include_exts = py,png,jpg,kv,atlas,json,ttf,wav,ogg

# (El archivo principal debe llamarse main.py)

# Versión de la app
version = 1.0.0

# Dependencias (pygame-ce es la versión moderna de pygame, recomendada para Android)
requirements = python3,pygame-ce

# Orientación: portrait = vertical (como el juego 480x800)
orientation = portrait

# Pantalla completa
fullscreen = 1

# Permisos Android (este juego no necesita permisos especiales)
# android.permissions = INTERNET

# Arquitecturas a compilar (cubre la mayoría de celulares)
android.archs = arm64-v8a,armeabi-v7a

# API de Android (ajustar si hace falta)
android.api = 33
android.minapi = 24
# android.ndk = 25b   # descomentar solo si tu setup lo requiere

# Aceptar licencias del SDK automáticamente
android.accept_sdk_license = True

# Bootstrap de python-for-android (sdl2 es el que usa pygame)
p4a.bootstrap = sdl2

# (Opcional) Icono y splash: descomentar y poner tus archivos
# icon.filename = %(source.dir)s/icon.png
# presplash.filename = %(source.dir)s/presplash.png

# Modo de log
log_level = 2


[buildozer]

# Nivel de log de buildozer (0 = error, 1 = info, 2 = debug)
log_level = 2

# Advertencia al ejecutar como root
warn_on_root = 1
