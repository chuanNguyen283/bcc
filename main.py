import telebot
import requests
import pandas as pd
from datetime import datetime, timedelta
import threading
from flask import Flask
import os


# Điền Token của bạn vào đây

TELEGRAM_BOT_TOKEN = "7940359228:AAHALTRYhvS4Rq_kvNlOrz5sbSVwroF_0ZE"
bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)

# Hàm hỗ trợ định dạng ngày
def format_date(date_str):
    if not date_str:
        return ""
    try:
        dt = pd.to_datetime(date_str)
        return dt.strftime('%d/%m/%Y %H:%M:%S')
    except Exception:
        return date_str 

# Hàm chính: Gọi API và tạo file Excel
def tao_bao_cao_tuan():
    now = datetime.now()
    start_of_week = (now - timedelta(days=now.weekday())).strftime('%Y-%m-%d')

    url = "https://quik.works/api/incidents"
    headers = {
        "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VySWQiOjU2LCJlbWFpbCI6ImtoYW5odGRAdmluYXR0aS52biIsInJvbGUiOiJlbXBsb3llZSIsImlhdCI6MTc3NjQ3ODA3MiwiZXhwIjoxNzc3MDgyODcyfQ.wTc8eBkHb6GHIZywzEBa_pH-k95jFAAf8c9eiYNRyGw",
        "Accept": "application/json"
    }

    response = requests.get(url, headers=headers)
    data = response.json()
    if isinstance(data, dict) and "data" in data:
        data = data["data"]

    result = []
    for item in data:
        created_at = item.get("createdAt", "")
        
        if created_at and str(created_at) >= start_of_week:
            # Lấy và định dạng ngày
            completed_at = item.get("completedAt", "")
            str_created = format_date(created_at)
            str_completed = format_date(completed_at)
            time_str = f"{str_created} - {str_completed}" if str_completed else str_created
                
            # Gọi API chi tiết
            incident_id = item.get("id")
            detail_url = f"https://quik.works/api/incidents/{incident_id}"
            detail_data = requests.get(detail_url, headers=headers).json()
            
            if isinstance(detail_data, dict) and "data" in detail_data:
                detail_data = detail_data["data"]
                
            # Xử lý Service Name
            affected_services = detail_data.get("affectedServices", [])
            final_service_name = ""
            if isinstance(affected_services, list):
                names = [srv.get("name", "") for srv in affected_services if isinstance(srv, dict)]
                final_service_name = ", ".join(names)
            elif isinstance(affected_services, dict):
                final_service_name = affected_services.get("name", "")
            
            # Xử lý Phân loại
            priority_map = {"critical": "Tối Khẩn", "high": "Cao", "medium": "Trung Bình", "low": "Thấp"}
            raw_priority = str(item.get("priority", "")).lower() 
            translated_priority = priority_map.get(raw_priority, item.get("priority"))
                
            row = {
                "Dịch vụ": final_service_name, 
                "Thời gian xử lý": time_str,
                "Phân Loại Lỗi": translated_priority,
                "Tiêu đề": item.get("title"),
                "Chi tiết lỗi": item.get("description"),
                "Kết quả xử lý": item.get("completionNote")
            }
            result.append(row)

    # Xuất ra file Excel
    df = pd.DataFrame(result)
    filename = "BCTUAN.xlsx"
    df.to_excel(filename, index=False)
    return filename

# Lắng nghe lệnh /baocao từ Telegram
@bot.message_handler(commands=['baocao'])
def handle_baocao(message):
    bot.reply_to(message, "Đang tổng hợp báo cáo, vui lòng đợi chút nhé...")
    try:
        filename = tao_bao_cao_tuan()
        with open(filename, "rb") as file:
            bot.send_document(message.chat.id, file)
    except Exception as e:
        bot.reply_to(message, f"Có lỗi xảy ra: {e}")


if __name__ == "__main__":
    bot.infinity_polling()
