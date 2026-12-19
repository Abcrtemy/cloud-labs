# ЛР4. Развёртывание Flask в Minikube

Приложение ЛР3 запускается в одноузловом кластере Minikube на Mac. OrbStack предоставляет Docker, Minikube поднимает локальный Kubernetes, а `kubectl` управляет его ресурсами. Flask отправляет фото в облачный API VK Cloud Vision и показывает результат. Локальный вариант согласован с преподавателем. [Ранее проверенный вариант на ВМ VK Cloud](docs/vk-cloud-k3s.md)

## 1. Что установлено и что где работает

Kubernetes управляет запуском контейнеров и их сетевым взаимодействием. Кластер состоит из управляющих компонентов (control plane) и узлов, на которых работают Pod. В Minikube эти роли совмещены на одном узле. Docker-драйвер запускает этот узел в контейнере внутри среды OrbStack, а Kubernetes запускает в нём Pod через containerd.

`kubectl` — клиент командной строки для API Kubernetes. Он подключается к кластеру, выбранному в kubeconfig. Им можно управлять и локальным, и облачным Kubernetes. `kubectl apply` отправляет YAML в API, а контроллеры Kubernetes приводят кластер к указанному в YAML состоянию.

На Mac Apple Silicon используй ARM-образ приложения. В этой рабочей копии Minikube и kubectl установлены в `.tools/`.

[Minikube](https://minikube.sigs.k8s.io/docs/start/) · [Docker-драйвер](https://minikube.sigs.k8s.io/docs/drivers/docker/) · [Компоненты Kubernetes](https://kubernetes.io/docs/concepts/overview/components/)

## 2. Запуск Minikube

Открой OrbStack и перейди в папку `lab4`:

```bash
export PATH="$PWD/.tools:$PATH"
docker context show
docker info --format '{{.ServerVersion}}'
minikube version
kubectl version --client
```

Если запускаешь из свежего клона, установи Minikube и совместимый kubectl по официальному руководству. На этом Mac они уже установлены. Запусти кластер:

```bash
minikube start -p lab4 --driver=docker --container-runtime=containerd \
  --nodes=1 --cpus=2 --memory=2048 --kubernetes-version=v1.35.11
kubectl --context lab4 get nodes -o wide
```

Профиль `lab4` выбирает отдельный локальный кластер. Аргумент `--context lab4` в командах kubectl гарантирует, что они обращаются именно к этому кластеру. Узел должен отображаться как `Ready`.

Для пункта задания об интерактивном туториале выполни [Hello Minikube](https://kubernetes.io/docs/tutorials/hello-minikube/): создай учебный Deployment, посмотри Pod, открой Service и удали учебные ресурсы после проверки. Этот сценарий можно пройти на уже запущенном Minikube.

## 3. Собрать и загрузить образ

Выполняй из `lab4`:

```bash
docker buildx build --platform linux/arm64 --load -t lab4-vision:1.0 .
minikube -p lab4 image load --daemon lab4-vision:1.0
minikube -p lab4 image ls | grep lab4-vision
```

Docker-образ содержит исходники Flask и его зависимости. `minikube image load` переносит образ в среду запуска контейнеров внутри кластера. В Deployment указан тот же образ и политика `IfNotPresent`, поэтому готовый локальный образ можно использовать без скачивания из реестра.

## 4. Применить YAML

Выполняй на Mac в каталоге `lab4`. Используй настроенный `../lab3/.env` с действующим токеном Vision. В свежем клоне можно создать собственный `.env` из `.env.example` и заменить путь.

```bash
kubectl --context lab4 apply -f k8s/namespace.yaml

kubectl --context lab4 -n lab4 create secret generic vision-settings \
  --from-env-file=../lab3/.env --dry-run=client -o yaml \
  | kubectl --context lab4 -n lab4 apply --server-side -f -

kubectl --context lab4 -n lab4 apply -f k8s/deployment.yaml -f k8s/service.yaml
kubectl --context lab4 -n lab4 rollout status deployment/lab4-vision --timeout=150s
kubectl --context lab4 -n lab4 get deployment,pods,services
```

Ожидаемый результат — Deployment `1/1`, Pod `Running` и Service типа `ClusterIP`. Если Pod не готов:

```bash
kubectl --context lab4 -n lab4 get pods
kubectl --context lab4 -n lab4 describe pod ИМЯ_POD
kubectl --context lab4 -n lab4 logs deployment/lab4-vision
```

При `ImagePullBackOff` проверь загрузку образа в Minikube и совпадение тегов. Если менял Secret, перезапусти приложение командой `kubectl --context lab4 -n lab4 rollout restart deployment/lab4-vision`.

## 5. Открыть сайт

```bash
kubectl --context lab4 -n lab4 port-forward service/lab4-vision 8085:80
```

Оставь терминал открытым и открой http://127.0.0.1:8085. Здесь порт 8085 зарезервирован для Minikube, 8083 использовался локальной ЛР3, а 8084 — облачным вариантом ЛР4 через SSH.

Путь запроса в локальном варианте: браузер на порту 8085 → kubectl port-forward → Service на порту 80 → Pod с Flask на порту 5000 → VK Cloud Vision. Для проверки загрузи фото и получи список объектов. `curl -fsS http://127.0.0.1:8085/healthz` проверяет доступность веб-сервера.

В отдельном терминале можно открыть Kubernetes Dashboard:

```bash
minikube -p lab4 dashboard --url
```

Команда `minikube service ... --url` из методички обычно используется для сервиса NodePort. В этой работе Service имеет тип ClusterIP, доступ открывается через port-forward.

## 6. Объяснение YAML для защиты

YAML — текстовый формат с отступами. В каждом манифесте указывается версия API, тип ресурса в `kind`, имя и метки в `metadata`, желаемое состояние в `spec` (если оно требуется типу ресурса).

### namespace.yaml — пространство имён

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: lab4
```

Namespace группирует ресурсы одной лабораторной. В разных пространствах имён могут существовать ресурсы с одинаковыми именами. Флаг `-n lab4` выбирает это пространство при вызове kubectl. Namespace создаётся первым, чтобы в нём можно было создать Secret, Deployment и Service.

### deployment.yaml — запуск и управление экземплярами

| Поле | Что означает |
| --- | --- |
| `apiVersion: apps/v1`, `kind: Deployment` | Ресурс API для управления приложением. Deployment через ReplicaSet поддерживает заданное число Pod. |
| `metadata.name: lab4-vision` | Имя Deployment для команд kubectl. |
| `spec.replicas: 1` | Желаемое число экземпляров Pod. |
| `selector.matchLabels` | Метка, по которой Deployment выбирает свои Pod. Она совпадает с `template.metadata.labels`. |
| `template` | Шаблон, из которого создаются Pod. |
| `containers.name`, `image` | Имя контейнера и образ `lab4-vision:1.0`. |
| `imagePullPolicy: IfNotPresent` | Использовать образ, если он уже есть на узле, иначе попытаться скачать. |
| `containerPort: 5000` | Порт, на котором приложение слушает запросы внутри контейнера. |
| `envFrom.secretRef` | Передать токен и избранный провайдер из Secret как переменные окружения. |
| `readinessProbe` | Запрос к /healthz определяет, готов ли Pod обслуживать запросы. |
| `automountServiceAccountToken: false` | Приложение не получает служебный токен API Kubernetes, поскольку обращается только к Vision API. |

Pod — минимальная единица размещения Kubernetes, в данном случае содержит один контейнер Flask. При удалении Pod Deployment создаст новый. IP Pod может меняться.

### service.yaml — доступ к Pod

| Поле | Что означает |
| --- | --- |
| `kind: Service` | Стабильный адрес для обращения к готовым Pod. |
| `metadata.name: lab4-vision` | Имя сервиса. |
| `type: ClusterIP` | Внутренний IP кластера. |
| `selector: app.kubernetes.io/name: lab4-vision` | Метка, по которой Service находит Pod приложения. |
| `port: 80` | Порт, на котором доступен сам Service. |
| `targetPort: 5000` | Порт Flask внутри Pod. |

Service направляет запросы к готовым Pod с подходящей меткой. Он продолжает работать при замене Pod и изменении их числа.

Secret `vision-settings` создаётся из локального `.env` отдельной командой. Токен передаётся серверному приложению через переменные окружения и хранится вне Git.

[Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) · [Service](https://kubernetes.io/docs/concepts/services-networking/service/) · [Namespace](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/)

## 7. Что показать на защите

В отдельном терминале, в каталоге `lab4`, снова добавь инструменты в PATH:

```bash
export PATH="$PWD/.tools:$PATH"
kubectl --context lab4 get nodes
kubectl --context lab4 -n lab4 get deployment,pods,services
kubectl --context lab4 -n lab4 scale deployment/lab4-vision --replicas=2
kubectl --context lab4 -n lab4 rollout status deployment/lab4-vision
kubectl --context lab4 -n lab4 get deployment,pods -o wide
kubectl --context lab4 -n lab4 scale deployment/lab4-vision --replicas=1
```

При двух репликах покажи два Pod и `2/2` в Deployment. Они могут находиться на одном узле. Если используемый для проброса порта Pod был пересоздан, запусти port-forward заново.

| Команда | Для чего нужна |
| --- | --- |
| `get` | Показывает текущее состояние объектов Kubernetes. |
| `apply -f` | Создаёт или обновляет ресурс по YAML. |
| `rollout status` | Ждёт готовности Deployment. |
| `describe` | Показывает сведения о ресурсе и его события. |
| `logs` | Показывает вывод приложения внутри контейнера. |
| `port-forward` | Делает порт приложения доступным на Mac. |
| `scale --replicas=2` | Задаёт количество реплик Deployment. |

На защите можно сказать: «Я запустил одноузловой Kubernetes в Minikube через Docker-драйвер, собрал образ приложения из ЛР3 и загрузил его в кластер. Через kubectl применил манифесты Namespace, Deployment и Service, проверил запуск Pod, выполнил запрос распознавания фотографии через проброс порта и показал масштабирование до двух реплик».

После показа останови port-forward через Ctrl+C и кластер командой `minikube -p lab4 stop`. Ресурсы профиля сохранятся для следующего запуска.

## 8. Сдать работу

В Git-репозиторий входят исходники Flask, Dockerfile, каталог `k8s/`, README и образец настроек. Файлы `.env` и `.tools/` исключены. Для сдачи опубликуй репозиторий и отправь преподавателю ссылку.
