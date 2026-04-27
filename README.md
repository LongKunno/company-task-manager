# company-task-manager

Web app Django quản lý công việc nội bộ cho team nhỏ, tập trung vào CRUD Project/Task, filter/search/sort server-side, comment, dashboard và Docker-first setup.

## Chạy bằng Docker

```bash
docker compose up --build
```

Mở app tại `http://localhost:8000`.

Tạo user đăng nhập:

```bash
docker compose exec web python manage.py createsuperuser
```

Seed dữ liệu demo:

```bash
docker compose exec web python manage.py seed_demo
```

Seed dữ liệu lớn để kiểm tra performance:

```bash
docker compose exec web python manage.py seed_performance --tasks 1000000 --reset
```

Đo nhanh các query chính sau khi seed:

```bash
docker compose exec web python manage.py check_performance --repeat 3 --explain
```

Nếu cần đo thêm chi phí `COUNT(*)` chính xác trên list:

```bash
docker compose exec web python manage.py check_performance --include-count --repeat 3
```

Healthcheck:

```bash
curl http://localhost:8000/health/
```

## Chạy local không Docker

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
.venv/bin/python manage.py runserver
```

## Test

```bash
.venv/bin/python manage.py test
```

## Tài liệu BMad

Planning artifacts nằm trong `_bmad-output/planning-artifacts/`, gồm PRD, UX spec và architecture. Thư mục này đang được `.gitignore` theo cấu hình hiện tại.
