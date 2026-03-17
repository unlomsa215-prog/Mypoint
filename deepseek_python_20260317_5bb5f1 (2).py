import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime
import sqlite3
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# Токен бота
BOT_TOKEN = "8776344589:AAFP8mpew5nJ3tpr9x_9bOfyxyanyfyiK0Q"
ADMIN_CODE = "ADMIN REGISTER7134562972"

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Состояния для FSM
class ComplaintStates(StatesGroup):
    waiting_for_reason = State()
    waiting_for_evidence = State()
    waiting_for_confirmation = State()

class AdminStates(StatesGroup):
    waiting_for_code = State()
    in_panel = State()

class CommentStates(StatesGroup):
    waiting_for_comment = State()

# Создание базы данных
def init_database():
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    
    # Таблица жалоб
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            reason TEXT,
            evidence TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP,
            reviewed_by INTEGER,
            reviewed_at TIMESTAMP,
            views INTEGER DEFAULT 0
        )
    ''')
    
    # Таблица администраторов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            added_at TIMESTAMP
        )
    ''')
    
    # Таблица комментариев к жалобам
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id INTEGER,
            user_id INTEGER,
            username TEXT,
            comment TEXT,
            created_at TIMESTAMP,
            FOREIGN KEY (complaint_id) REFERENCES complaints (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Запуск базы данных
init_database()

# Функции для работы с БД
def add_complaint(user_id, username, reason, evidence):
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO complaints (user_id, username, reason, evidence, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, username, reason, evidence, datetime.now()))
    complaint_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return complaint_id

def get_pending_complaints():
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM complaints WHERE status = 'pending' ORDER BY created_at DESC
    ''')
    complaints = cursor.fetchall()
    conn.close()
    return complaints

def get_all_complaints():
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM complaints ORDER BY created_at DESC
    ''')
    complaints = cursor.fetchall()
    conn.close()
    return complaints

def get_complaint_by_id(complaint_id):
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM complaints WHERE id = ?', (complaint_id,))
    complaint = cursor.fetchone()
    
    # Увеличиваем счетчик просмотров
    if complaint:
        cursor.execute('UPDATE complaints SET views = views + 1 WHERE id = ?', (complaint_id,))
        conn.commit()
    
    conn.close()
    return complaint

def update_complaint_status(complaint_id, status, admin_id):
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE complaints 
        SET status = ?, reviewed_by = ?, reviewed_at = ?
        WHERE id = ?
    ''', (status, admin_id, datetime.now(), complaint_id))
    conn.commit()
    conn.close()

def is_admin(user_id):
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM admins WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def add_admin(user_id, username):
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO admins (user_id, username, added_at)
        VALUES (?, ?, ?)
    ''', (user_id, username, datetime.now()))
    conn.commit()
    conn.close()

def remove_admin(user_id):
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM admins WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

def get_all_admins():
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM admins ORDER BY added_at DESC')
    admins = cursor.fetchall()
    conn.close()
    return admins

def add_comment(complaint_id, user_id, username, comment):
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO comments (complaint_id, user_id, username, comment, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (complaint_id, user_id, username, comment, datetime.now()))
    comment_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return comment_id

def get_comments(complaint_id):
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM comments WHERE complaint_id = ? ORDER BY created_at ASC
    ''', (complaint_id,))
    comments = cursor.fetchall()
    conn.close()
    return comments

def get_forum_stats():
    conn = sqlite3.connect('complaints.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM complaints')
    total_complaints = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM comments')
    total_comments = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(DISTINCT user_id) FROM complaints')
    unique_users = cursor.fetchone()[0]
    
    cursor.execute('SELECT SUM(views) FROM complaints')
    total_views = cursor.fetchone()[0] or 0
    
    conn.close()
    
    return {
        'total_complaints': total_complaints,
        'total_comments': total_comments,
        'unique_users': unique_users,
        'total_views': total_views
    }

# Клавиатуры
def get_main_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Подать жалобу на kredigs", callback_data="new_complaint")],
        [InlineKeyboardButton(text="📋 Мои жалобы", callback_data="my_complaints")],
        [InlineKeyboardButton(text="🌐 Форум жалоб", callback_data="forum")],
        [InlineKeyboardButton(text="👑 Админ-панель", callback_data="admin_panel")]
    ])
    return keyboard

def get_forum_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Все жалобы", callback_data="forum_all")],
        [InlineKeyboardButton(text="⏳ На рассмотрении", callback_data="forum_pending")],
        [InlineKeyboardButton(text="✅ Одобренные", callback_data="forum_approved")],
        [InlineKeyboardButton(text="❌ Отклоненные", callback_data="forum_rejected")],
        [InlineKeyboardButton(text="📊 Статистика форума", callback_data="forum_stats")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
    ])
    return keyboard

def get_admin_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Новые жалобы", callback_data="admin_pending")],
        [InlineKeyboardButton(text="📊 Все жалобы", callback_data="admin_all")],
        [InlineKeyboardButton(text="👥 Управление админами", callback_data="admin_manage")],
        [InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="🌐 Модерация форума", callback_data="admin_forum")],
        [InlineKeyboardButton(text="🚪 Выйти", callback_data="admin_exit")]
    ])
    return keyboard

def get_complaint_keyboard(complaint_id, is_admin=False):
    if is_admin:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_{complaint_id}"),
                InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{complaint_id}")
            ],
            [InlineKeyboardButton(text="💬 Комментарии", callback_data=f"comments_{complaint_id}")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin")]
        ])
    else:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💬 Комментарии", callback_data=f"comments_{complaint_id}")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="forum")]
        ])
    return keyboard

def get_back_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
    ])
    return keyboard

def get_forum_back_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад в форум", callback_data="forum")]
    ])
    return keyboard

def get_comments_keyboard(complaint_id):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Написать комментарий", callback_data=f"add_comment_{complaint_id}")],
        [InlineKeyboardButton(text="🔄 Обновить", callback_data=f"refresh_comments_{complaint_id}")],
        [InlineKeyboardButton(text="🔙 Назад к жалобе", callback_data=f"view_complaint_{complaint_id}")]
    ])
    return keyboard

# Команда старт
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    welcome_text = (
        "🌟 *Добро пожаловать в бот для жалоб на игрока kredigs!* 🌟\n\n"
        "📌 *Что вы можете сделать:*\n"
        "• Подать жалобу на игрока\n"
        "• Просмотреть свои жалобы\n"
        "• Посетить форум жалоб\n"
        "• Участвовать в обсуждениях\n\n"
        "⚡ *Статусы жалоб:*\n"
        "🟡 *На рассмотрении* - жалоба ожидает проверки\n"
        "🟢 *Одобрена* - жалоба принята\n"
        "🔴 *Отклонена* - жалоба отклонена\n\n"
        "Для входа в админ-панель используйте команду /admin"
    )
    await message.answer(
        welcome_text,
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

# Команда для входа в админку
@dp.message(Command("admin"))
async def cmd_admin(message: types.Message, state: FSMContext):
    if is_admin(message.from_user.id):
        await state.set_state(AdminStates.in_panel)
        await message.answer(
            "👑 *Добро пожаловать в админ-панель!* 👑\n\nЗдесь вы можете управлять жалобами и форумом.",
            parse_mode="Markdown",
            reply_markup=get_admin_keyboard()
        )
    else:
        await state.set_state(AdminStates.waiting_for_code)
        await message.answer(
            "🔐 *Введите код доступа* для входа в админ-панель:",
            parse_mode="Markdown",
            reply_markup=get_back_keyboard()
        )

# Обработка кода доступа
@dp.message(AdminStates.waiting_for_code)
async def process_admin_code(message: types.Message, state: FSMContext):
    if message.text == ADMIN_CODE:
        add_admin(message.from_user.id, message.from_user.username or "NoUsername")
        await state.set_state(AdminStates.in_panel)
        await message.answer(
            "✅ *Доступ разрешен!* Добро пожаловать в админ-панель.",
            parse_mode="Markdown",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            "❌ *Неверный код доступа.* Попробуйте снова или нажмите 'Назад'.",
            parse_mode="Markdown",
            reply_markup=get_back_keyboard()
        )

# Обработка callback-запросов
@dp.callback_query()
async def process_callback(callback: types.CallbackQuery, state: FSMContext):
    # Возврат в главное меню
    if callback.data == "back_to_main":
        await state.clear()
        await callback.message.edit_text(
            "🌟 *Главное меню:*",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )
    
    # Возврат в админ-панель
    elif callback.data == "back_to_admin":
        if is_admin(callback.from_user.id):
            await callback.message.edit_text(
                "👑 *Админ-панель:*",
                parse_mode="Markdown",
                reply_markup=get_admin_keyboard()
            )
    
    # Форум
    elif callback.data == "forum":
        await callback.message.edit_text(
            "🌐 *Форум жалоб*\n\nВыберите категорию для просмотра:",
            parse_mode="Markdown",
            reply_markup=get_forum_keyboard()
        )
    
    # Статистика форума
    elif callback.data == "forum_stats":
        stats = get_forum_stats()
        text = (
            "📊 *Статистика форума*\n\n"
            f"📋 Всего жалоб: *{stats['total_complaints']}*\n"
            f"💬 Всего комментариев: *{stats['total_comments']}*\n"
            f"👥 Уникальных пользователей: *{stats['unique_users']}*\n"
            f"👁 Всего просмотров: *{stats['total_views']}*"
        )
        await callback.message.edit_text(
            text,
            parse_mode="Markdown",
            reply_markup=get_forum_back_keyboard()
        )
    
    # Все жалобы в форуме
    elif callback.data == "forum_all":
        complaints = get_all_complaints()
        if not complaints:
            await callback.message.edit_text(
                "📭 *На форуме пока нет жалоб.*",
                parse_mode="Markdown",
                reply_markup=get_forum_back_keyboard()
            )
        else:
            text = "📋 *Все жалобы на форуме:*\n\n"
            for c in complaints[:15]:  # Показываем последние 15
                status_emoji = "🟡" if c[6] == "pending" else "🟢" if c[6] == "approved" else "🔴"
                status_text = "На рассмотрении" if c[6] == "pending" else "Одобрена" if c[6] == "approved" else "Отклонена"
                text += f"{status_emoji} *#{c[0]}* от @{c[2]}\n"
                text += f"└ {status_text} | 👁 {c[9]} просмотров\n\n"
            
            # Добавляем кнопки для просмотра конкретных жалоб
            keyboard = InlineKeyboardMarkup(inline_keyboard=[])
            for c in complaints[:5]:  # Добавляем кнопки для первых 5
                keyboard.inline_keyboard.append([
                    InlineKeyboardButton(text=f"📄 Жалоба #{c[0]}", callback_data=f"view_complaint_{c[0]}")
                ])
            keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад в форум", callback_data="forum")])
            
            await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=keyboard)
    
    # Жалобы на рассмотрении в форуме
    elif callback.data == "forum_pending":
        conn = sqlite3.connect('complaints.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM complaints WHERE status = "pending" ORDER BY created_at DESC')
        complaints = cursor.fetchall()
        conn.close()
        
        if not complaints:
            await callback.message.edit_text(
                "📭 *Нет жалоб на рассмотрении.*",
                parse_mode="Markdown",
                reply_markup=get_forum_back_keyboard()
            )
        else:
            text = "🟡 *Жалобы на рассмотрении:*\n\n"
            for c in complaints[:15]:
                text += f"🟡 *#{c[0]}* от @{c[2]}\n"
                text += f"└ 👁 {c[9]} просмотров\n\n"
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[])
            for c in complaints[:5]:
                keyboard.inline_keyboard.append([
                    InlineKeyboardButton(text=f"📄 Жалоба #{c[0]}", callback_data=f"view_complaint_{c[0]}")
                ])
            keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад в форум", callback_data="forum")])
            
            await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=keyboard)
    
    # Одобренные жалобы в форуме
    elif callback.data == "forum_approved":
        conn = sqlite3.connect('complaints.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM complaints WHERE status = "approved" ORDER BY created_at DESC')
        complaints = cursor.fetchall()
        conn.close()
        
        if not complaints:
            await callback.message.edit_text(
                "📭 *Нет одобренных жалоб.*",
                parse_mode="Markdown",
                reply_markup=get_forum_back_keyboard()
            )
        else:
            text = "🟢 *Одобренные жалобы:*\n\n"
            for c in complaints[:15]:
                text += f"🟢 *#{c[0]}* от @{c[2]}\n"
                text += f"└ 👁 {c[9]} просмотров\n\n"
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[])
            for c in complaints[:5]:
                keyboard.inline_keyboard.append([
                    InlineKeyboardButton(text=f"📄 Жалоба #{c[0]}", callback_data=f"view_complaint_{c[0]}")
                ])
            keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад в форум", callback_data="forum")])
            
            await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=keyboard)
    
    # Отклоненные жалобы в форуме
    elif callback.data == "forum_rejected":
        conn = sqlite3.connect('complaints.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM complaints WHERE status = "rejected" ORDER BY created_at DESC')
        complaints = cursor.fetchall()
        conn.close()
        
        if not complaints:
            await callback.message.edit_text(
                "📭 *Нет отклоненных жалоб.*",
                parse_mode="Markdown",
                reply_markup=get_forum_back_keyboard()
            )
        else:
            text = "🔴 *Отклоненные жалобы:*\n\n"
            for c in complaints[:15]:
                text += f"🔴 *#{c[0]}* от @{c[2]}\n"
                text += f"└ 👁 {c[9]} просмотров\n\n"
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[])
            for c in complaints[:5]:
                keyboard.inline_keyboard.append([
                    InlineKeyboardButton(text=f"📄 Жалоба #{c[0]}", callback_data=f"view_complaint_{c[0]}")
                ])
            keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад в форум", callback_data="forum")])
            
            await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=keyboard)
    
    # Просмотр конкретной жалобы
    elif callback.data.startswith("view_complaint_"):
        complaint_id = int(callback.data.split("_")[2])
        complaint = get_complaint_by_id(complaint_id)
        
        if complaint:
            status_emoji = "🟡" if complaint[6] == "pending" else "🟢" if complaint[6] == "approved" else "🔴"
            status_text = "На рассмотрении" if complaint[6] == "pending" else "Одобрена" if complaint[6] == "approved" else "Отклонена"
            
            text = (
                f"{status_emoji} *Жалоба #{complaint[0]}*\n\n"
                f"👤 *Автор:* @{complaint[2]}\n"
                f"📅 *Дата:* {complaint[7][:19]}\n"
                f"📊 *Статус:* {status_text}\n"
                f"👁 *Просмотров:* {complaint[9]}\n\n"
                f"📝 *Причина:*\n{complaint[3]}\n\n"
                f"📎 *Доказательства:*\n{complaint[4]}"
            )
            
            is_admin_user = is_admin(callback.from_user.id)
            await callback.message.edit_text(
                text,
                parse_mode="Markdown",
                reply_markup=get_complaint_keyboard(complaint_id, is_admin_user)
            )
    
    # Комментарии к жалобе
    elif callback.data.startswith("comments_"):
        complaint_id = int(callback.data.split("_")[1])
        comments = get_comments(complaint_id)
        
        if not comments:
            text = f"💬 *Комментарии к жалобе #{complaint_id}*\n\n📭 Пока нет комментариев."
        else:
            text = f"💬 *Комментарии к жалобе #{complaint_id}*\n\n"
            for comment in comments:
                text += f"👤 @{comment[3]}: {comment[4]}\n"
                text += f"└ {comment[5][:19]}\n\n"
        
        await callback.message.edit_text(
            text,
            parse_mode="Markdown",
            reply_markup=get_comments_keyboard(complaint_id)
        )
    
    # Добавление комментария
    elif callback.data.startswith("add_comment_"):
        complaint_id = int(callback.data.split("_")[2])
        await state.update_data(complaint_id=complaint_id)
        await state.set_state(CommentStates.waiting_for_comment)
        await callback.message.edit_text(
            f"✏️ *Напишите ваш комментарий к жалобе #{complaint_id}:*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Отмена", callback_data=f"comments_{complaint_id}")]
            ])
        )
    
    # Обновление комментариев
    elif callback.data.startswith("refresh_comments_"):
        complaint_id = int(callback.data.split("_")[2])
        comments = get_comments(complaint_id)
        
        if not comments:
            text = f"💬 *Комментарии к жалобе #{complaint_id}*\n\n📭 Пока нет комментариев."
        else:
            text = f"💬 *Комментарии к жалобе #{complaint_id}*\n\n"
            for comment in comments:
                text += f"👤 @{comment[3]}: {comment[4]}\n"
                text += f"└ {comment[5][:19]}\n\n"
        
        await callback.message.edit_text(
            text,
            parse_mode="Markdown",
            reply_markup=get_comments_keyboard(complaint_id)
        )
    
    # Новая жалоба
    elif callback.data == "new_complaint":
        await state.set_state(ComplaintStates.waiting_for_reason)
        await callback.message.edit_text(
            "📝 *Опишите причину жалобы на игрока kredigs:*\n(максимум 500 символов)",
            parse_mode="Markdown",
            reply_markup=get_back_keyboard()
        )
    
    # Мои жалобы
    elif callback.data == "my_complaints":
        conn = sqlite3.connect('complaints.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM complaints WHERE user_id = ? ORDER BY created_at DESC
        ''', (callback.from_user.id,))
        complaints = cursor.fetchall()
        conn.close()
        
        if not complaints:
            await callback.message.edit_text(
                "📭 *У вас пока нет жалоб.*",
                parse_mode="Markdown",
                reply_markup=get_back_keyboard()
            )
        else:
            text = "📋 *Ваши жалобы:*\n\n"
            for c in complaints:
                status_emoji = "🟡" if c[6] == "pending" else "🟢" if c[6] == "approved" else "🔴"
                status_text = "На рассмотрении" if c[6] == "pending" else "Одобрена" if c[6] == "approved" else "Отклонена"
                text += f"{status_emoji} *Жалоба #{c[0]}* - {status_text}\n"
                text += f"└ {c[7][:19]}\n\n"
            await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=get_back_keyboard())
    
    # Админ-панель
    elif callback.data == "admin_panel":
        if is_admin(callback.from_user.id):
            await state.set_state(AdminStates.in_panel)
            await callback.message.edit_text(
                "👑 *Админ-панель:*",
                parse_mode="Markdown",
                reply_markup=get_admin_keyboard()
            )
        else:
            await callback.answer("⛔ У вас нет доступа к админ-панели!", show_alert=True)
    
    # Новые жалобы (админ)
    elif callback.data == "admin_pending":
        if is_admin(callback.from_user.id):
            complaints = get_pending_complaints()
            if not complaints:
                await callback.message.edit_text(
                    "📭 *Новых жалоб нет.*",
                    parse_mode="Markdown",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin")]
                    ])
                )
            else:
                await callback.message.delete()
                for complaint in complaints:
                    text = (
                        f"🟡 *Жалоба #{complaint[0]}*\n"
                        f"👤 *От:* @{complaint[2]} (ID: {complaint[1]})\n"
                        f"📅 *Дата:* {complaint[7]}\n"
                        f"📝 *Причина:* {complaint[3]}\n"
                        f"📎 *Доказательства:* {complaint[4]}"
                    )
                    await callback.message.answer(text, parse_mode="Markdown", reply_markup=get_complaint_keyboard(complaint[0], True))
    
    # Все жалобы (админ)
    elif callback.data == "admin_all":
        if is_admin(callback.from_user.id):
            complaints = get_all_complaints()
            if not complaints:
                await callback.message.edit_text(
                    "📭 *Жалоб нет.*",
                    parse_mode="Markdown",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin")]
                    ])
                )
            else:
                text = "📊 *Все жалобы:*\n\n"
                for c in complaints[:10]:
                    status_emoji = "🟡" if c[6] == "pending" else "🟢" if c[6] == "approved" else "🔴"
                    text += f"{status_emoji} *#{c[0]}* от @{c[2]} - {c[7][:10]}\n"
                text += "\n🔍 Используйте кнопки ниже для просмотра"
                
                keyboard = InlineKeyboardMarkup(inline_keyboard=[])
                for c in complaints[:5]:
                    keyboard.inline_keyboard.append([
                        InlineKeyboardButton(text=f"📄 Жалоба #{c[0]}", callback_data=f"view_complaint_{c[0]}")
                    ])
                keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin")])
                
                await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=keyboard)
    
    # Управление админами
    elif callback.data == "admin_manage":
        if is_admin(callback.from_user.id):
            admins = get_all_admins()
            text = "👥 *Список администраторов:*\n\n"
            for admin in admins:
                text += f"👑 @{admin[1]} (ID: {admin[0]})\n"
            text += "\n🔐 Новые админы могут войти по коду доступа"
            await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=get_back_keyboard())
    
    # Статистика (админ)
    elif callback.data == "admin_stats":
        if is_admin(callback.from_user.id):
            conn = sqlite3.connect('complaints.db')
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM complaints')
            total = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM complaints WHERE status = "pending"')
            pending = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM complaints WHERE status = "approved"')
            approved = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM complaints WHERE status = "rejected"')
            rejected = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(DISTINCT user_id) FROM complaints')
            users = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM comments')
            comments = cursor.fetchone()[0]
            
            conn.close()
            
            text = (
                "📈 *Статистика:*\n\n"
                f"📊 Всего жалоб: *{total}*\n"
                f"🟡 На рассмотрении: *{pending}*\n"
                f"🟢 Одобрено: *{approved}*\n"
                f"🔴 Отклонено: *{rejected}*\n"
                f"👥 Пользователей: *{users}*\n"
                f"💬 Комментариев: *{comments}*"
            )
            await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=get_back_keyboard())
    
    # Модерация форума (админ)
    elif callback.data == "admin_forum":
        if is_admin(callback.from_user.id):
            await callback.message.edit_text(
                "🌐 *Модерация форума*\n\nВыберите действие:",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="📋 Все жалобы", callback_data="admin_all")],
                    [InlineKeyboardButton(text="🟡 На рассмотрении", callback_data="admin_pending")],
                    [InlineKeyboardButton(text="🗑 Очистить комментарии", callback_data="admin_clear_comments")],
                    [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin")]
                ])
            )
    
    # Очистка комментариев (админ)
    elif callback.data == "admin_clear_comments":
        if is_admin(callback.from_user.id):
            conn = sqlite3.connect('complaints.db')
            cursor = conn.cursor()
            cursor.execute('DELETE FROM comments')
            conn.commit()
            conn.close()
            
            await callback.answer("✅ Все комментарии удалены!", show_alert=True)
            await callback.message.edit_text(
                "✅ *Комментарии успешно удалены*",
                parse_mode="Markdown",
                reply_markup=get_back_keyboard()
            )
    
    # Выход из админки
    elif callback.data == "admin_exit":
        await state.clear()
        await callback.message.edit_text(
            "👋 *Вы вышли из админ-панели*",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )
    
    # Одобрение жалобы
    elif callback.data.startswith("approve_"):
        if is_admin(callback.from_user.id):
            complaint_id = int(callback.data.split("_")[1])
            update_complaint_status(complaint_id, "approved", callback.from_user.id)
            
            # Уведомление пользователя
            conn = sqlite3.connect('complaints.db')
            cursor = conn.cursor()
            cursor.execute('SELECT user_id FROM complaints WHERE id = ?', (complaint_id,))
            user_id = cursor.fetchone()[0]
            conn.close()
            
            try:
                await bot.send_message(
                    user_id,
                    f"🟢 *Ваша жалоба #{complaint_id} была одобрена администрацией!*",
                    parse_mode="Markdown"
                )
            except:
                pass
            
            await callback.answer("✅ Жалоба одобрена!")
            await callback.message.edit_text(
                f"🟢 *Жалоба #{complaint_id} одобрена*",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin")]
                ])
            )
    
    # Отклонение жалобы
    elif callback.data.startswith("reject_"):
        if is_admin(callback.from_user.id):
            complaint_id = int(callback.data.split("_")[1])
            update_complaint_status(complaint_id, "rejected", callback.from_user.id)
            
            # Уведомление пользователя
            conn = sqlite3.connect('complaints.db')
            cursor = conn.cursor()
            cursor.execute('SELECT user_id FROM complaints WHERE id = ?', (complaint_id,))
            user_id = cursor.fetchone()[0]
            conn.close()
            
            try:
                await bot.send_message(
                    user_id,
                    f"🔴 *Ваша жалоба #{complaint_id} была отклонена администрацией.*",
                    parse_mode="Markdown"
                )
            except:
                pass
            
            await callback.answer("❌ Жалоба отклонена!")
            await callback.message.edit_text(
                f"🔴 *Жалоба #{complaint_id} отклонена*",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_admin")]
                ])
            )

# Обработка текста для жалобы
@dp.message(ComplaintStates.waiting_for_reason)
async def process_complaint_reason(message: types.Message, state: FSMContext):
    if len(message.text) > 500:
        await message.answer("❌ *Слишком длинное сообщение.* Максимум 500 символов.", parse_mode="Markdown")
        return
    
    await state.update_data(reason=message.text)
    await state.set_state(ComplaintStates.waiting_for_evidence)
    await message.answer(
        "📎 *Отправьте ссылки на доказательства* (скриншоты, видео и т.д.):\n"
        "(можно отправить несколько ссылок через запятую или 'нет' если доказательств нет)",
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )

# Обработка доказательств
@dp.message(ComplaintStates.waiting_for_evidence)
async def process_complaint_evidence(message: types.Message, state: FSMContext):
    await state.update_data(evidence=message.text)
    data = await state.get_data()
    
    # Сохраняем жалобу
    complaint_id = add_complaint(
        message.from_user.id,
        message.from_user.username or "NoUsername",
        data['reason'],
        data['evidence']
    )
    
    await state.clear()
    await message.answer(
        f"✅ *Жалоба #{complaint_id} успешно отправлена!*\n\n"
        f"🟡 *Статус:* На рассмотрении\n\n"
        f"Ожидайте рассмотрения администрацией.",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )
    
    # Уведомление админам
    admins = get_all_admins()
    for admin in admins:
        try:
            await bot.send_message(
                admin[0],
                f"📢 *Новая жалоба #{complaint_id}* от @{message.from_user.username}\n"
                f"Для просмотра зайдите в админ-панель",
                parse_mode="Markdown"
            )
        except:
            pass

# Обработка комментариев
@dp.message(CommentStates.waiting_for_comment)
async def process_comment(message: types.Message, state: FSMContext):
    data = await state.get_data()
    complaint_id = data.get('complaint_id')
    
    if not complaint_id:
        await state.clear()
        return
    
    add_comment(complaint_id, message.from_user.id, message.from_user.username or "NoUsername", message.text)
    
    await state.clear()
    await message.answer(
        f"✅ *Комментарий добавлен к жалобе #{complaint_id}!*",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )
    
    # Показываем обновленные комментарии
    comments = get_comments(complaint_id)
    text = f"💬 *Комментарии к жалобе #{complaint_id}*\n\n"
    for comment in comments:
        text += f"👤 @{comment[3]}: {comment[4]}\n"
        text += f"└ {comment[5][:19]}\n\n"
    
    await message.answer(text, parse_mode="Markdown", reply_markup=get_comments_keyboard(complaint_id))

# Запуск бота
async def main():
    print("🤖 Бот запущен и работает как часы!")
    print("🌟 Форум жалоб активен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())