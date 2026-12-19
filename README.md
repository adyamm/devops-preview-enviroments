# Вариант 4. Временные тестовые окружения Git-веток

Jenkins запускает проверку выбранной ветки и управляет жизненным циклом её
окружения. Docker собирает образ из конкретного коммита и выделяет свободный
порт на 127.0.0.1. JSON с URL, веткой, SHA и контейнером доступен в артефактах.

## Подготовка

В Ubuntu нужны Jenkins с Pipeline и Git, Git, Python 3 и Docker Engine.
Пользователь агента Jenkins должен иметь доступ к локальному Docker.
Используйте доверенный учебный репозиторий. Для этой демонстрации подойдёт
новый публичный репозиторий GitHub с именем devops-preview-environments,
созданный пустым.

В каталоге проекта:

```bash
git init -b main
git add .
git commit -m "Add branch preview pipeline"
git remote add origin https://github.com/adyamm/devops-preview-environments.git
git push -u origin main
```

Создайте задание **Pipeline** с именем `branch-preview`. В разделе **Pipeline**
выберите **Pipeline script from SCM → Git**, введите HTTPS-адрес этого
репозитория, ветку `*/main` и путь `Jenkinsfile`. Первый **Build Now** применит
параметры из Jenkinsfile и создаст preview для `main`.

## Демонстрация

Из каталога проекта создайте две ветки с разными версиями:

```bash
git switch -c feature/blue main
printf 'blue preview\n' > version.txt
git add version.txt
git commit -m "Show blue preview version"
git push -u origin feature/blue
git switch -c feature/green main
printf 'green preview\n' > version.txt
git add version.txt
git commit -m "Show green preview version"
git push -u origin feature/green
git switch main
```

1. Через **Build with Parameters** запустите `deploy` для `feature/blue` и
   `feature/green`. Возьмите адреса из артефактов `preview-result.json`.
   Откройте оба URL из Ubuntu. Ответы покажут разные версии и порты.
2. Повторите `deploy` для `feature/blue`. В артефакте ожидаются
   `action: reused` и те же URL и ID контейнера.
3. Запустите `deploy` для `does-not-exist`. В журнале ожидается ошибка
   Checkout branch. Убедитесь, что оба ранее созданных URL отвечают.
4. Запустите `remove` для `feature/blue`. Проверьте прежние URL командой
   `curl --fail --max-time 3 URL`. Для Blue ожидается ошибка подключения,
   для Green — ответ с версией. Повторное удаление вернёт пустой список.

По завершении через ACTION=remove можно удалить оставшиеся окружения main
и feature/green. Образы хранятся локально и могут использоваться повторно.

## Проверки

```bash
python3 -m unittest -v
sudo -u jenkins docker version
```

Если одна ветка получает новый коммит, Jenkins проверяет новый контейнер
перед удалением предыдущего контейнера этой ветки. При замене Docker может
выделить другой порт. Актуальный URL публикуется по итогам запуска.
