from flask import Flask, render_template, request, redirect, url_for
app = Flask(__name__)
tasks = [
]
next_id = 1
@app.route('/')
def index():
    return render_template('indexx.html', tasks=tasks)
@app.route('/add', methods=['POST'])
def add():
    global next_id
    text = request.form.get('text', '').strip()
    if text:
        tasks.append({"id": next_id, "text": text, "done": False})
        next_id += 1
    return redirect(url_for('index'))
@app.route('/toggle/<int:task_id>', methods=['POST'])
def toggle(task_id):
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = not task["done"]
            break
    return redirect(url_for('index'))
@app.route('/delete/<int:task_id>', methods=['POST'])
def delete(task_id):
    global tasks
    tasks = [t for t in tasks if t["id"] != task_id]
    return redirect(url_for('index'))
if __name__ == '__main__':
    app.run(debug=True)