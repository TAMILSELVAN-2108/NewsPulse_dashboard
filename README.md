🌍 NewsPulse – AI Powered News Intelligence Dashboard

🚀 An interactive AI-driven news analytics dashboard built using Streamlit, NLP, and Python, designed to analyze global news in real-time.

📌 Project Overview

NewsPulse is a smart dashboard that:

Collects and processes news data

Applies Natural Language Processing (NLP)

Visualizes insights using interactive charts

It helps users and admins understand:

Trending topics

Public sentiment

Keyword patterns

News impact

🎯 Key Features
👤 User Dashboard

📊 Overview Analytics (KPIs, impact score)

📰 Dataset Explorer with filters

📈 Trending Keywords

☁️ Word Cloud Visualization

📚 Topic Modeling (LDA-based)

😊 Sentiment Analysis (Positive/Neutral/Negative)

⚡ Impact Level & Pipeline Metrics

🧑‍💼 Admin Dashboard

Includes all user features + advanced controls:

👥 User Management

Create users

Reset passwords

Delete users

🔐 Login History Tracking

📝 Content Manager

Edit news data

Delete records

Search & pagination

📊 System Monitoring & Analytics

🏗️ System Architecture
User/Admin → Streamlit UI → Backend (Python)
                           ↓
                     NLP Processing
                           ↓
                      SQLite Database
                           ↓
                   Visualization (Plotly)
🧠 AI & NLP Features

🧾 Text preprocessing & tokenization

🏷️ Topic classification using keyword patterns

😊 Sentiment analysis using:

NLTK (VADER)

TextBlob (fallback)

🔑 Keyword extraction

☁️ Word cloud generation

⚙️ Tech Stack
Layer	Technology
Frontend	Streamlit
Backend	Python
Database	SQLite
Visualization	Plotly
NLP	NLTK, TextBlob
Authentication	bcrypt
🔐 Authentication System

Secure login system

Password hashing (bcrypt)

Role-based access:

Admin

User

Login history tracking

📂 Project Structure
📁 NewsPulse
│── app.py                 # Main entry point
│── dashboard.py          # UI dashboard pages
│── auth.py               # Authentication logic
│── user_management.py    # Admin user controls
│── content_manager.py    # Dataset editing
│── utils.py              # NLP + helpers
│── newspulse.db          # SQLite database
│── README.md             # Project documentation
🚀 Installation & Setup
1️⃣ Clone the Repository
git clone https://github.com/your-username/newspulse.git
cd newspulse
2️⃣ Install Dependencies
pip install -r requirements.txt
3️⃣ Run the Application
streamlit run app.py
📊 Example Use Cases

📈 News trend analysis

🧠 Public sentiment monitoring

🏢 Media analytics platforms

🎓 Academic NLP projects

📊 Business intelligence dashboards

🔮 Future Enhancements

🌐 Live news API integration

🤖 AI chatbot for news insights

📱 Mobile responsive UI

📊 Advanced ML models (BERT, LLMs)

🔔 Real-time alerts

🏁 Conclusion

NewsPulse is a complete AI-powered news analytics system that combines:

NLP intelligence

Data visualization

Secure user management

It provides real-time insights into global news trends and sentiment.

👨‍💻 Author

Tamil Selvan T
🎓 Engineering Student
📌 Project: AI News Intelligence Dashboard

⭐ Support

If you like this project:

⭐ Star the repo

🍴 Fork it

🛠️ Contribute
