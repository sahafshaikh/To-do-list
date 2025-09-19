from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
import os
import json
import csv
import io
from sqlalchemy import and_, or_, func

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload folder if it doesn't exist
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

db = SQLAlchemy(app)

# Database Models
class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    completed = db.Column(db.Boolean, default=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    date_completed = db.Column(db.DateTime, nullable=True)
    priority = db.Column(db.String(20), default='medium')
    due_date = db.Column(db.DateTime, nullable=True)
    category = db.Column(db.String(50), nullable=True)
    tags = db.Column(db.String(200), nullable=True)
    position = db.Column(db.Integer, default=0)
    archived = db.Column(db.Boolean, default=False)
    recurring = db.Column(db.String(20), nullable=True)
    time_spent = db.Column(db.Integer, default=0)
    reminder = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    subtasks = db.relationship('Subtask', backref='parent_todo', lazy=True, cascade='all, delete-orphan')
    attachments = db.relationship('Attachment', backref='todo', lazy=True, cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='todo', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'content': self.content,
            'description': self.description,
            'completed': self.completed,
            'date_created': self.date_created.strftime('%Y-%m-%d %H:%M:%S'),
            'date_completed': self.date_completed.strftime('%Y-%m-%d %H:%M:%S') if self.date_completed else None,
            'priority': self.priority,
            'due_date': self.due_date.strftime('%Y-%m-%d') if self.due_date else None,
            'category': self.category,
            'tags': self.tags.split(',') if self.tags else [],
            'position': self.position,
            'archived': self.archived,
            'recurring': self.recurring,
            'time_spent': self.time_spent,
            'reminder': self.reminder.strftime('%Y-%m-%d %H:%M') if self.reminder else None,
            'subtasks': [subtask.to_dict() for subtask in self.subtasks],
            'attachments': [att.to_dict() for att in self.attachments],
            'comments_count': len(self.comments)
        }

class Subtask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(200), nullable=False)
    completed = db.Column(db.Boolean, default=False)
    todo_id = db.Column(db.Integer, db.ForeignKey('todo.id'), nullable=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'content': self.content,
            'completed': self.completed,
            'todo_id': self.todo_id
        }

class Attachment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200), nullable=False)
    original_filename = db.Column(db.String(200), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    todo_id = db.Column(db.Integer, db.ForeignKey('todo.id'), nullable=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_size': self.file_size,
            'upload_date': self.upload_date.strftime('%Y-%m-%d %H:%M:%S'),
            'todo_id': self.todo_id
        }

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    color = db.Column(db.String(7), default='#3b82f6')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color
        }

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    author = db.Column(db.String(100), default='User')
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    todo_id = db.Column(db.Integer, db.ForeignKey('todo.id'), nullable=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'content': self.content,
            'author': self.author,
            'date_created': self.date_created.strftime('%Y-%m-%d %H:%M:%S'),
            'todo_id': self.todo_id
        }

# Create tables
with app.app_context():
    db.create_all()
    
    # Add default categories if they don't exist
    default_categories = [
        {'name': 'Personal', 'color': '#3b82f6'},
        {'name': 'Work', 'color': '#10b981'},
        {'name': 'Shopping', 'color': '#f59e0b'},
        {'name': 'Health', 'color': '#ef4444'},
        {'name': 'Study', 'color': '#8b5cf6'}
    ]
    
    for cat in default_categories:
        existing = Category.query.filter_by(name=cat['name']).first()
        if not existing:
            new_cat = Category(name=cat['name'], color=cat['color'])
            db.session.add(new_cat)
    
    try:
        db.session.commit()
    except:
        db.session.rollback()

@app.route('/')
def index():
    todos = Todo.query.filter_by(archived=False).order_by(Todo.position, Todo.date_created.desc()).all()
    categories = Category.query.all()
    # Pass current datetime to template
    return render_template('index.html', todos=todos, categories=categories, now=datetime.now())

@app.route('/search')
def search():
    query = request.args.get('q', '')
    category = request.args.get('category', '')
    priority = request.args.get('priority', '')
    
    todos = Todo.query.filter_by(archived=False)
    
    if query:
        todos = todos.filter(
            or_(
                Todo.content.contains(query),
                Todo.description.contains(query),
                Todo.tags.contains(query)
            )
        )
    
    if category:
        todos = todos.filter_by(category=category)
    
    if priority:
        todos = todos.filter_by(priority=priority)
    
    todos = todos.order_by(Todo.position, Todo.date_created.desc()).all()
    
    return jsonify({'success': True, 'todos': [todo.to_dict() for todo in todos]})

@app.route('/add', methods=['POST'])
def add_todo():
    try:
        data = request.get_json()
        
        # Get the highest position
        max_position = db.session.query(func.max(Todo.position)).scalar() or 0
        
        new_todo = Todo(
            content=data.get('content'),
            description=data.get('description'),
            priority=data.get('priority', 'medium'),
            category=data.get('category'),
            tags=','.join(data.get('tags', [])) if data.get('tags') else None,
            position=max_position + 1,
            recurring=data.get('recurring')
        )
        
        if data.get('due_date'):
            new_todo.due_date = datetime.strptime(data.get('due_date'), '%Y-%m-%d')
        
        if data.get('reminder'):
            new_todo.reminder = datetime.strptime(data.get('reminder'), '%Y-%m-%dT%H:%M')
        
        db.session.add(new_todo)
        db.session.commit()
        
        # Add subtasks if any
        for subtask_content in data.get('subtasks', []):
            if subtask_content.strip():
                subtask = Subtask(content=subtask_content, todo_id=new_todo.id)
                db.session.add(subtask)
        
        db.session.commit()
        return jsonify({'success': True, 'todo': new_todo.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/update/<int:id>', methods=['PUT'])
def update_todo(id):
    todo = Todo.query.get_or_404(id)
    data = request.get_json()
    
    try:
        if 'content' in data:
            todo.content = data['content']
        if 'description' in data:
            todo.description = data['description']
        if 'completed' in data:
            todo.completed = data['completed']
            if data['completed']:
                todo.date_completed = datetime.utcnow()
            else:
                todo.date_completed = None
        if 'priority' in data:
            todo.priority = data['priority']
        if 'category' in data:
            todo.category = data['category']
        if 'tags' in data:
            todo.tags = ','.join(data['tags']) if data['tags'] else None
        if 'due_date' in data:
            if data['due_date']:
                todo.due_date = datetime.strptime(data['due_date'], '%Y-%m-%d')
            else:
                todo.due_date = None
        if 'reminder' in data:
            if data['reminder']:
                todo.reminder = datetime.strptime(data['reminder'], '%Y-%m-%dT%H:%M')
            else:
                todo.reminder = None
        if 'time_spent' in data:
            todo.time_spent = data['time_spent']
        
        db.session.commit()
        return jsonify({'success': True, 'todo': todo.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/reorder', methods=['POST'])
def reorder_todos():
    data = request.get_json()
    todo_ids = data.get('todo_ids', [])
    
    try:
        for index, todo_id in enumerate(todo_ids):
            todo = Todo.query.get(todo_id)
            if todo:
                todo.position = index
        
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/archive/<int:id>', methods=['PUT'])
def archive_todo(id):
    todo = Todo.query.get_or_404(id)
    
    try:
        todo.archived = True
        if not todo.completed:
            todo.completed = True
            todo.date_completed = datetime.utcnow()
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/unarchive/<int:id>', methods=['PUT'])
def unarchive_todo(id):
    todo = Todo.query.get_or_404(id)
    
    try:
        todo.archived = False
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/archives')
def get_archives():
    try:
        archived_todos = Todo.query.filter_by(archived=True).order_by(Todo.date_completed.desc()).all()
        return jsonify({'success': True, 'todos': [todo.to_dict() for todo in archived_todos]})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/subtask/add/<int:todo_id>', methods=['POST'])
def add_subtask(todo_id):
    data = request.get_json()
    
    try:
        subtask = Subtask(
            content=data.get('content'),
            todo_id=todo_id
        )
        
        db.session.add(subtask)
        db.session.commit()
        return jsonify({'success': True, 'subtask': subtask.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/subtask/toggle/<int:id>', methods=['PUT'])
def toggle_subtask(id):
    subtask = Subtask.query.get_or_404(id)
    
    try:
        subtask.completed = not subtask.completed
        db.session.commit()
        return jsonify({'success': True, 'completed': subtask.completed})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/subtask/delete/<int:id>', methods=['DELETE'])
def delete_subtask(id):
    subtask = Subtask.query.get_or_404(id)
    
    try:
        db.session.delete(subtask)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/comment/add/<int:todo_id>', methods=['POST'])
def add_comment(todo_id):
    data = request.get_json()
    
    try:
        comment = Comment(
            content=data.get('content'),
            author=data.get('author', 'User'),
            todo_id=todo_id
        )
        
        db.session.add(comment)
        db.session.commit()
        return jsonify({'success': True, 'comment': comment.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/comments/<int:todo_id>')
def get_comments(todo_id):
    try:
        comments = Comment.query.filter_by(todo_id=todo_id).order_by(Comment.date_created.desc()).all()
        return jsonify({'success': True, 'comments': [comment.to_dict() for comment in comments]})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/upload/<int:todo_id>', methods=['POST'])
def upload_file(todo_id):
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    try:
        # Secure the filename
        original_filename = file.filename
        filename = secure_filename(file.filename)
        # Add timestamp to avoid duplicates
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        
        # Save file
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Get file size
        file_size = os.path.getsize(filepath)
        
        # Create attachment record
        attachment = Attachment(
            filename=filename,
            original_filename=original_filename,
            file_size=file_size,
            todo_id=todo_id
        )
        
        db.session.add(attachment)
        db.session.commit()
        
        return jsonify({'success': True, 'attachment': attachment.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/export/<format>')
def export_todos(format):
    try:
        todos = Todo.query.filter_by(archived=False).all()
        
        if format == 'json':
            output = json.dumps([todo.to_dict() for todo in todos], indent=2)
            return send_file(
                io.BytesIO(output.encode()),
                mimetype='application/json',
                as_attachment=True,
                download_name=f'todos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            )
        
        elif format == 'csv':
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Content', 'Description', 'Priority', 'Category', 'Due Date', 'Completed', 'Tags'])
            
            for todo in todos:
                writer.writerow([
                    todo.content,
                    todo.description or '',
                    todo.priority,
                    todo.category or '',
                    todo.due_date.strftime('%Y-%m-%d') if todo.due_date else '',
                    'Yes' if todo.completed else 'No',
                    todo.tags or ''
                ])
            
            return send_file(
                io.BytesIO(output.getvalue().encode()),
                mimetype='text/csv',
                as_attachment=True,
                download_name=f'todos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            )
        else:
            return jsonify({'success': False, 'error': 'Invalid format'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/stats')
def get_stats():
    try:
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        
        # Basic stats
        total = Todo.query.filter_by(archived=False).count()
        completed = Todo.query.filter_by(archived=False, completed=True).count()
        active = Todo.query.filter_by(archived=False, completed=False).count()
        
        # Overdue tasks
        overdue = Todo.query.filter(
            and_(
                Todo.archived == False,
                Todo.completed == False,
                Todo.due_date < datetime.now()
            )
        ).count()
        
        # Completed this week
        completed_this_week = Todo.query.filter(
            and_(
                Todo.date_completed >= datetime.combine(week_ago, datetime.min.time()),
                Todo.archived == False
            )
        ).count()
        
        # By category
        category_stats = db.session.query(
            Todo.category, 
            func.count(Todo.id)
        ).filter_by(archived=False).group_by(Todo.category).all()
        
        by_category = {}
        for cat, count in category_stats:
            if cat:
                by_category[cat] = count
        
        # By priority
        priority_stats = db.session.query(
            Todo.priority,
            func.count(Todo.id)
        ).filter_by(archived=False).group_by(Todo.priority).all()
        
        by_priority = {}
        for priority, count in priority_stats:
            by_priority[priority] = count
        
        # Daily completion for the week
        daily_completions = []
        for i in range(7):
            date = week_ago + timedelta(days=i)
            count = Todo.query.filter(
                and_(
                    func.date(Todo.date_completed) == date,
                    Todo.archived == False
                )
            ).count()
            daily_completions.append(count)
        
        stats = {
            'total': total,
            'completed': completed,
            'active': active,
            'overdue': overdue,
            'completed_this_week': completed_this_week,
            'by_category': by_category,
            'by_priority': by_priority,
            'daily_completions': daily_completions,
            'completion_rate': round((completed / total * 100) if total > 0 else 0, 1)
        }
        
        return jsonify({'success': True, 'stats': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/categories', methods=['GET', 'POST'])
def categories():
    if request.method == 'POST':
        data = request.get_json()
        
        try:
            category = Category(
                name=data.get('name'),
                color=data.get('color', '#3b82f6')
            )
            
            db.session.add(category)
            db.session.commit()
            return jsonify({'success': True, 'category': category.to_dict()})
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'error': 'Category already exists'}), 400
    
    try:
        categories = Category.query.all()
        return jsonify({'success': True, 'categories': [cat.to_dict() for cat in categories]})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/delete/<int:id>', methods=['DELETE'])
def delete_todo(id):
    todo = Todo.query.get_or_404(id)
    
    try:
        db.session.delete(todo)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/toggle/<int:id>', methods=['PUT'])
def toggle_todo(id):
    todo = Todo.query.get_or_404(id)
    
    try:
        todo.completed = not todo.completed
        if todo.completed:
            todo.date_completed = datetime.utcnow()
            
            # Handle recurring todos
            if todo.recurring:
                new_todo = Todo(
                    content=todo.content,
                    description=todo.description,
                    priority=todo.priority,
                    category=todo.category,
                    tags=todo.tags,
                    recurring=todo.recurring,
                    position=todo.position
                )
                
                if todo.due_date:
                    if todo.recurring == 'daily':
                        new_todo.due_date = todo.due_date + timedelta(days=1)
                    elif todo.recurring == 'weekly':
                        new_todo.due_date = todo.due_date + timedelta(weeks=1)
                    elif todo.recurring == 'monthly':
                        new_todo.due_date = todo.due_date + timedelta(days=30)
                
                db.session.add(new_todo)
        else:
            todo.date_completed = None
        
        db.session.commit()
        return jsonify({'success': True, 'completed': todo.completed})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True)