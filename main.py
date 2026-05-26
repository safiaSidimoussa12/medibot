from app import app
import routes  # Import routes to register them

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
