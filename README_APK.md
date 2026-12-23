# Space Invaders -> APK (Android)

Este proyecto ya quedó preparado para compilar con **Buildozer** (python-for-android).

## Archivos
- `main.py`: juego (adaptado para guardar en una ruta escribible en Android).
- `buildozer.spec`: configuración de la app (nombre, versión, requisitos, etc.).

## Opción recomendada (Windows): WSL2 + Ubuntu

> Buildozer no corre nativo en Windows. Usá WSL2.

### 1) Instalar WSL2 (PowerShell como administrador)
```powershell
wsl --install -d Ubuntu
```
Reiniciá si te lo pide y completá la instalación de Ubuntu.

### 2) Instalar dependencias (dentro de Ubuntu/WSL)
```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip \
  autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev \
  libtinfo5 cmake libffi-dev libssl-dev automake

pip3 install --user --upgrade buildozer cython virtualenv
# Asegurate de tener ~/.local/bin en el PATH:
echo 'export PATH=$PATH:~/.local/bin' >> ~/.bashrc
source ~/.bashrc
```

### 3) Copiar el proyecto al home de Linux (importante)
No compiles desde `/mnt/c/...` (da problemas de permisos). Copialo al home:
```bash
mkdir -p ~/spaceinvaders
cp /mnt/c/Proyectos/Juego\ para\ celular/main.py ~/spaceinvaders/
cp /mnt/c/Proyectos/Juego\ para\ celular/buildozer.spec ~/spaceinvaders/
cd ~/spaceinvaders
```

### 4) Compilar el APK (debug)
```bash
buildozer -v android debug
```
- La primera vez tarda bastante (descarga Android SDK/NDK). Es normal.
- Si todo sale bien, el APK queda en: `~/spaceinvaders/bin/spaceinvaders-1.0.0-arm64-v8a_armeabi-v7a-debug.apk`

### 5) Pasarlo al celular
- Copiá el APK a Windows para enviarlo fácil:
  ```bash
  cp bin/*.apk /mnt/c/Proyectos/Juego\ para\ celular/
  ```
- Mandalo al celular (WhatsApp/cable/Drive) e instalalo.
- En Android puede pedir habilitar "Instalar apps de orígenes desconocidos".

## Notas
- **Firma/release (Play Store):** `buildozer android release` requiere configurar una keystore.
- **Si falla la compilación:** pegá el error; lo más común es alguna dependencia faltante o versión de NDK/JDK. Probar también con `android.ndk = 25b` (ya está en el spec) o ajustar `android.api`.
- **Nombre/paquete:** podés cambiarlos en `buildozer.spec` (`title`, `package.name`, `package.domain`, `version`).
- **Icono:** descomentá `icon.filename` en `buildozer.spec` y poné un PNG (por ej. 512x512).

## Alternativa sin instalar nada local (GitHub Actions)
Si no querés usar WSL, podés subir esta carpeta a un repo de GitHub y usar una Action que ejecute Buildozer en Linux para generar el APK. Si querés, te preparo también el workflow `.yml`.
