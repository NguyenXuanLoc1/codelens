# CodeLens — AI Code Quality Analyzer

Web app phân tích chất lượng code Python. Upload file .py → xem metrics ngay trên trình duyệt.

## Cấu trúc project
```
quality_web/
├── app.py              ← Flask backend
├── requirements.txt    ← Dependencies
├── render.yaml         ← Render deploy config
└── templates/
    └── index.html      ← Frontend UI
```

## Chạy local
```bash
pip install -r requirements.txt
python app.py
# Mở http://localhost:5000
```

## Deploy lên Render.com (miễn phí)

1. Push folder này lên GitHub repo mới
2. Vào https://render.com → Sign in bằng GitHub
3. New → Web Service → chọn repo vừa push
4. Render tự nhận `render.yaml` → nhấn Deploy
5. Chờ 2-3 phút → có link web public!
