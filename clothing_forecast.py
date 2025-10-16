import telebot
from telebot import types
import requests
import json
import sqlite3
import random

# токен телеграм-бота
TOKEN  = 'TOKEN'
# API-ключ для авторизации на Open Weather
API_KEY  = 'KEY'

bot=telebot.TeleBot(TOKEN)

TYPES = ['man', 'woman', 'boy', 'girl'] # типы людей
text_types = ['Мужчина', 'Женщина', 'Мальчик', 'Девочка'] # названия типов людей

# словарь, ключами которого являются типы людей, а значениями словари
# в этих словарях ключи - температура воздуха, причем рекомендации даются для промежутков температур 20-30, 10-20, 0-10 и т.д.
# значения - списки картинок с одеждой, подходящей для такой погоды-
WEAR ={
	# мужчины
	TYPES[0] : {
	-20: ["man_winter.jpg", "man_winter2.jpg", "man_winter3.jpg"],
	-10: ["man_winter4.jpg", "man_winter5.jpg", "man_winter6.jpg"],
	  0: ["man_autumn.jpg", "man_autumn2.jpg", "man_autumn3.jpg"],
	 10: ["man_spring.jpg", "man_spring2.jpg", "man_spring3.jpg"],
	 20: ["man_summer4.jpg", "man_summer5.jpg", "man_summer6.jpg"],
	 30: ["man_summer.jpg", "man_summer2.jpg", "man_summer3.jpg"]
	},
	# женщины
	TYPES[1]: {
	-20: ["woman_winter.jpg", "woman_winter2.jpg", "woman_winter3.jpg"],
	-10: ["woman_winter4.jpg", "woman_winter5.jpg", "woman_winter6.jpg"],
	  0: ["woman_autumn.jpg", "woman_autumn2.jpg", "woman_autumn3.jpg"],
	 10: ["woman_spring.jpg", "woman_spring2.jpg", "woman_spring3.jpg"],
	 20: ["woman_summer4.jpg", "woman_summer4.jpg","woman_summer6.jpg"],
	 30: ["woman_summer.jpg", "woman_summer2.jpg", "woman_summer3.jpg"]
	},
	# мальчики
	TYPES[2]: {
	-20: ["boy_winter.jpg", "boy_winter2.jpg", "boy_winter3.jpg"],
	-10: ["boy_winter4.jpg", "boy_winter5.jpg", "boy_winter6.jpg"],
	  0: ["boy_autumn.jpg", "boy_autumn2.jpg", "boy_autumn3.jpg"],
	 10: ["boy_spring.jpg", "boy_spring2.jpg", "boy_spring3.jpg"],
	 20: ["boy_summer4.jpg", "boy_summer5.jpg", "boy_summer6.jpg"],
	 30: ["boy_summer.jpg", "boy_summer2.jpg","boy_summer3.jpg"]
	},
	# девочки
	TYPES[3]: {
	-20: ["girl_winter.jpg", "girl_winter2.jpg", "girl_winter4.jpg"],
	-10: ["girl_winter3.jpg", "girl_winter5.jpg", "girl_winter6.jpg"],
	  0: ["girl_autumn.jpg", "girl_autumn2.jpg", "girl_autumn3.jpg"],
	 10: ["girl_spring.jpg", "girl_spring2.jpg", "girl_spring3.jpg"],
	 20: ["girl_summer4.jpg", "girl_summer5.jpg", "girl_summer6.jpg"],
	 30: ["girl_summer.jpg", "girl_summer1.jpg", "girl_summer2.jpg"]
	}
}

# в базе данных создается таблица для хранения данных пользователя:
# id-чата, тип и город
conn = sqlite3.connect('database.db')
cur = conn.cursor()
# создаем таблицу пользователи, если она не была создана ранее
# со столбцами: id-чата с пользователем (будет первичным ключом), тип человека, город, в котором живет человек
cur.execute("CREATE TABLE IF NOT EXISTS users(chat_id INT PRIMARY KEY, type TEXT, city TEXT)")
conn.commit()
conn.close()

# функция сохранения информации в базу
def set_to_db(chat_id, type, city):
	conn = sqlite3.connect('database.db')
	cur = conn.cursor()
	# проверяем, существует ли запись о данном пользователе
	cur.execute(f"SELECT chat_id FROM users WHERE chat_id = '{chat_id}'")
	if cur.fetchone() is None:
		# если запись не нашлась, то вставляем запись о пользователе
		cur.execute(f"INSERT INTO users(chat_id, type, city) VALUES({chat_id}, '{city}', '{type}')")
	else:
		# если пользователь уже есть в базе, то обновляем его данные
		cur.execute(f"UPDATE users SET type = '{type}', city = '{city}' WHERE chat_id = {chat_id}")
	conn.commit()
	conn.close()

# функция получения информации из базы возвращает тип и город
def get_from_db(chat_id):
	conn = sqlite3.connect('database.db')
	cur = conn.cursor()
	# получаем запись о пользователе по id
	cur.execute(f"SELECT * FROM users WHERE chat_id = {chat_id}")
	# извлекаем запись из курсора
	record = cur.fetchone()
	conn.close()
	# извлекаем запись из курсора
	# если пользователь найден, то возвращаем тип и город
	if record != None:			
		type = record[1] # получаем тип
		city = record[2] # получаем город
		return type, city
	# если пользователя нет, то возвращаем пустые строки
	else:
		return "",""

# функция создания клавиатуры кнопок с типами людей
def create_type_keyboard():
	keyboard = types.InlineKeyboardMarkup(row_width=4)
	buttons = []
	for i, type in enumerate(TYPES):
		# создаем кнопку с текстом - русским названием, и данными с типом  - английским названием
		button = types.InlineKeyboardButton(text_types[i], callback_data=type)
		# добавляем кнопку в массив кнопок
		buttons.append(button)
	keyboard.add(*buttons)
	return keyboard

# функция получения прогноза погоды с помощью сервиса Open Weather
# возвращает температуру воздуха и как она ощущается
def get_city_weather(id, city):
	try:
		# создаем запрос, указывая ключ и город
		response = requests.get(f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric&lang=ru")
		# получаем словарь с данными из json-строки
		# формат json-строки можно посмотреть по ссылке https://openweathermap.org/current#current_JSON
		data = json.loads(response.text).get("main")
		temp = data.get("temp")
		feels_like = data.get("feels_like")
		print(f"{data}\n{temp}\n{feels_like}")
		return temp, feels_like
	except Exception as e:
			bot.send_message(id, f"❌ Прогноз погоды для города {city} не найден")
			print(f"При отправке погоды для {city} вызвано исключение {e}")
			return None, None

# функция для сообщения по выбору типа
def type_message(message):
	bot.send_message(message.chat.id, "⚙️ Укажите информацию о себе.",
						reply_markup=create_type_keyboard())

# обработчик команды /start		
@bot.message_handler(commands=['start'])
def start(message):
	# получаем данные о пользователе из базы, если он уже зарегистрирован
	# если не зарегистрирован, то тип и город будут пустой строкой
	type, city = get_from_db(message.chat.id)
	# сохраняем данные в базу
	set_to_db(message.chat.id, type, city)
	bot.send_message(message.chat.id, '🤚 Добро пожаловать в "Прогноз одежды"!')
	# вызываем функцию для отправки сообщения о выборе типа
	type_message(message)

# обработчик команды /type		
@bot.message_handler(commands=['type'])
def edit_type(message):
	# вызываем функцию для отправки сообщения о выборе типа
	type_message(message)

# обработчик команды /city		
@bot.message_handler(commands=['city'])
def edit_city(message):
	bot.send_message(message.chat.id, "🏠 Укажите новый город.")

# обработчик команды /forecast для получения прогноза одежды	
@bot.message_handler(commands=['forecast'])
def message_hadler(message):
	# получаем данные о пользователе из базы
	type, city = get_from_db(message.chat.id)
	# запрашиваем температуру воздуха и как она ощущается у сервиса Open Weather по названию города
	temp, feels_like = get_city_weather(message.chat.id, city)
	# если температура меньше -20, то ставим -20, так как это все равно морозная зима
	if feels_like < -20:
		feels_like = -20
	# если температура больше 30, то ставим 30, так как это все равно жаркое лето
	if feels_like > 30:
		feels_like = 30
	# округляем температуру воздуха до десятков градусов
	# так как список с рекомендациями дает варианты для промежутков 20-30 градусов, 10-20 градусов, 0-10 градусов и т.д.
	round_temp = int(feels_like - feels_like % 10)
	print(round_temp)
	#bot.send_message(message.chat.id, round_temp) # эту строчку можно использовать для понимания округления температуры
	# получаем список по типу
	temp_dict = WEAR.get(type)
	# получаем список картинок по температурному промежутку
	image_list = temp_dict.get(round_temp)
	# выбираем случайную картинку с набором одежды
	image_file = random.choice(image_list)
	# открываем файл картинки
	with open(f'img/{image_file}', 'rb') as img:
		# отправляем картинку и текст
		bot.send_photo(message.chat.id, img, caption=f"👕 Рекомендации по одежде.\nВ городе <b>{city}</b> сегодня {temp}, ощущается как <b>{feels_like}</b> градусов Цельсия.", parse_mode='HTML')

# обработчик текстовых сообщений, воспринимает все сообщения как город
@bot.message_handler(content_types=['text'])
def message_hadler(message):
	type, city = get_from_db(message.chat.id)
	new_city = message.text
	# с помощью запроса к сервису погоды проверяем существует ли такой город
	temp, feels_like = get_city_weather(message.chat.id, new_city)
	if temp == None:
		bot.send_message(message.chat.id, f"❌ Город {new_city} не найден. Попробуйте еще раз.")
	else:
		set_to_db(message.chat.id, type, new_city)
		bot.send_message(message.chat.id, f'''✅ Информация сохранена. 
											\n⚙️ Для изменения типа напишите /type.
											\n🏠 Для изменения города напишите /city.
		   									\n👕 Для получения прогноза используйте команду /forecast''')

# обработчик обратного вызова записывает выбранный тип	
@bot.callback_query_handler(func=lambda call: True)
def handler(call):
	type, city = get_from_db(call.message.chat.id)
	# получаем тип из данных кнопки
	new_type = call.data
	print(call)
	if new_type in TYPES:
		set_to_db(call.message.chat.id, new_type, city)
		bot.send_message(call.message.chat.id, f'''✅ Информация сохранена. 
											\n⚙️ Для изменения типа напишите /type.
											\n🏠 Для изменения города напишите /city.
		   									\n👕 Для получения прогноза используйте команду /forecast''')
		# уведомляем сервер телеграм, что запрос обратного вызова обработан
		bot.answer_callback_query(call.id)


bot.polling(none_stop=True, interval=0)