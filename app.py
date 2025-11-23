
"""
import os
from datetime import datetime # <-- YEH ADD KAREIN
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# --- Configuration ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'my_secret_key' # Isse change kar sakte hain

# Database Config
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Upload Config (Photos kahan save hongi)
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

db = SQLAlchemy(app)

# --- Helper Function for Files ---
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Database Models ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    roll_number = db.Column(db.String(20), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone_number = db.Column(db.String(15))
    course = db.Column(db.String(50))
    gender = db.Column(db.String(10))
    father_name = db.Column(db.String(100))
    mother_name = db.Column(db.String(100))
    
    # Naye Columns
    address = db.Column(db.String(250))
    aadhar_number = db.Column(db.String(12))
    dob = db.Column(db.String(20))
    photo_filename = db.Column(db.String(100))
    hs_marksheet = db.Column(db.String(100))
    inter_marksheet = db.Column(db.String(100))
    
    # Yeh line Student ko Fee se jodti hai
    fees = db.relationship('Fee', backref='student', lazy=True)


# --- NAYA TABLE: Fee ---
class Fee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Integer, nullable=False)
    date_paid = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    description = db.Column(db.String(200), nullable=False) # e.g., "Exam Fee", "April Month"
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)

# --- Routes ---
@app.route('/')
@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # 1. Basic Stats
    total_students = Student.query.count()
    male_students = Student.query.filter_by(gender='Male').count()
    female_students = Student.query.filter_by(gender='Female').count()
    
    # 2. Course-Wise Calculation (Naya Logic)
    all_students = Student.query.all()
    course_data = {} 
    
    for student in all_students:
        c_name = student.course
        # Agar course ka naam khaali hai toh 'Other' maano
        if not c_name: 
            c_name = "Unknown"
        
        # Dictionary mein count badhao
        if c_name in course_data:
            course_data[c_name] += 1
        else:
            course_data[c_name] = 1
            
    # Template ko data bhejo
    return render_template('index.html', 
                           total=total_students, 
                           male=male_students, 
                           female=female_students,
                           course_data=course_data) # <-- Yeh naya data hai


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Account Created!', 'success')
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.check_password(request.form['password']):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('home'))
        else:
            flash('Invalid Login', 'danger')
    return render_template('login.html')

@app.route('/add_student', methods=['GET', 'POST'])
def add_student():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        # Text Data
        roll_number = request.form['roll_number']
        full_name = request.form['full_name']
        email = request.form['email']
        phone_number = request.form['phone_number']
        course = request.form['course']
        gender = request.form['gender']
        father_name = request.form['father_name']
        mother_name = request.form['mother_name']
        address = request.form['address']
        aadhar_number = request.form['aadhar_number']
        dob = request.form['dob']

        # File Saving Function
        def save_file(file_name_in_form):
            if file_name_in_form not in request.files: return None
            file = request.files[file_name_in_form]
            if file.filename == '': return None
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                return filename
            return None

        # Save Files
        photo = save_file('photo')
        hs = save_file('hs_marksheet')
        inter = save_file('inter_marksheet')

        new_student = Student(
            roll_number=roll_number, full_name=full_name, email=email,
            phone_number=phone_number, course=course, gender=gender,
            father_name=father_name, mother_name=mother_name,
            address=address, aadhar_number=aadhar_number, dob=dob,
            photo_filename=photo, hs_marksheet=hs, inter_marksheet=inter
        )

        db.session.add(new_student)
        db.session.commit()
        flash('Student Added Successfully!', 'success')
        return redirect(url_for('show_students'))

    return render_template('add_student.html')


@app.route('/show_students')
def show_students():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    # 1. Check karein user kya dhoondh raha hai (URL se data lo)
    search_query = request.args.get('search')
    course_filter = request.args.get('course')
    gender_filter = request.args.get('gender')
    
    page_title = "All Student Records" # Default Title

    # --- LOGIC SHURU ---

    if search_query:
        # Agar Search Box mein kuch likha hai
        search_term = f"%{search_query}%"
        all_students = Student.query.filter(
            (Student.full_name.like(search_term)) | 
            (Student.roll_number.like(search_term))
        ).all()
        flash(f'Search results for "{search_query}"', 'info')
        
    elif course_filter:
        # Agar Course Card par click kiya hai (Jaise ?course=O Level)
        all_students = Student.query.filter_by(course=course_filter).all()
        page_title = f"Students in Course: {course_filter}"
        
    elif gender_filter:
        # Agar Boys/Girls Card par click kiya hai (Jaise ?gender=Male)
        all_students = Student.query.filter_by(gender=gender_filter).all()
        page_title = f"Students List: {gender_filter}"
        
    else:
        # Agar kisi Card par click nahi kiya (View All), toh Sab dikhao
        all_students = Student.query.all()

    # HTML page ko filtered list bhejo
    return render_template('show_students.html', students=all_students, title=page_title)


# --- DELETE ROUTE ---
@app.route('/delete/<int:id>')
def delete_student(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    student = Student.query.get_or_404(id)
    try:
        db.session.delete(student)
        db.session.commit()
        flash('Student Deleted Successfully', 'success')
    except:
        flash('Error deleting student', 'danger')
        
    return redirect(url_for('show_students'))

# --- EDIT ROUTE ---
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_student(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    student = Student.query.get_or_404(id)

    if request.method == 'POST':
        # Text Data Update
        student.roll_number = request.form['roll_number']
        student.full_name = request.form['full_name']
        student.email = request.form['email']
        student.phone_number = request.form['phone_number']
        student.course = request.form['course']
        student.gender = request.form['gender']
        student.father_name = request.form['father_name']
        student.mother_name = request.form['mother_name']
        student.address = request.form['address']
        student.aadhar_number = request.form['aadhar_number']
        student.dob = request.form['dob']

        # File Update Helper
        def update_file(file_field_name):
            if file_field_name in request.files:
                file = request.files[file_field_name]
                if file.filename != '' and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    return filename
            return None

        # Check karein agar nayi file upload hui hai toh update karein
        new_photo = update_file('photo')
        if new_photo: student.photo_filename = new_photo

        new_hs = update_file('hs_marksheet')
        if new_hs: student.hs_marksheet = new_hs

        new_inter = update_file('inter_marksheet')
        if new_inter: student.inter_marksheet = new_inter

        try:
            db.session.commit()
            flash('Student Updated Successfully!', 'success')
            return redirect(url_for('show_students'))
        except:
            flash('Error updating student', 'danger')

    return render_template('edit_student.html', student=student)



# --- FEE MANAGEMENT ROUTES ---

# 1. Fees Jama Karne ka Page
@app.route('/add_fee/<int:student_id>', methods=['GET', 'POST'])
def add_fee(student_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    student = Student.query.get_or_404(student_id)

    if request.method == 'POST':
        amount = request.form['amount']
        description = request.form['description']
        
        # Database mein fee save karein
        new_fee = Fee(amount=amount, description=description, student_id=student.id)
        db.session.add(new_fee)
        db.session.commit()
        
        flash(f'Fee of Rs.{amount} added for {student.full_name}!', 'success')
        return redirect(url_for('view_fees', student_id=student.id))

    return render_template('add_fee.html', student=student)


# 2. Fee History Dekhne ka Page
@app.route('/view_fees/<int:student_id>')
def view_fees(student_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    student = Student.query.get_or_404(student_id)
    fees = Fee.query.filter_by(student_id=student_id).all()
    
    # Total Fee Calculate karein
    total_paid = sum(fee.amount for fee in fees)
    
    return render_template('view_fees.html', student=student, fees=fees, total=total_paid)


# --- Server Start (Yeh sabse aakhir mein hona chahiye) ---
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', debug=True)

    """
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# --- Configuration ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'my_secret_key'

# Database Config
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Upload Config
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

db = SQLAlchemy(app)

# --- Helper Function ---
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Database Models ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    roll_number = db.Column(db.String(20), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone_number = db.Column(db.String(15))
    course = db.Column(db.String(50))
    gender = db.Column(db.String(10))
    father_name = db.Column(db.String(100))
    mother_name = db.Column(db.String(100))
    address = db.Column(db.String(250))
    aadhar_number = db.Column(db.String(12))
    dob = db.Column(db.String(20))
    photo_filename = db.Column(db.String(100))
    hs_marksheet = db.Column(db.String(100))
    inter_marksheet = db.Column(db.String(100))
    
    # Relationship with Fee
    fees = db.relationship('Fee', backref='student', lazy=True, cascade="all, delete")

class Fee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Integer, nullable=False)
    date_paid = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    description = db.Column(db.String(200), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)

# --- Routes ---

@app.route('/')
@app.route('/home')
def home():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    total_students = Student.query.count()
    male_students = Student.query.filter_by(gender='Male').count()
    female_students = Student.query.filter_by(gender='Female').count()
    
    all_students = Student.query.all()
    course_data = {} 
    for student in all_students:
        c_name = student.course if student.course else "Unknown"
        course_data[c_name] = course_data.get(c_name, 0) + 1
            
    return render_template('index.html', total=total_students, male=male_students, female=female_students, course_data=course_data)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Account Created!', 'success')
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.check_password(request.form['password']):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('home'))
        else:
            flash('Invalid Login', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    return redirect(url_for('login'))

@app.route('/add_student', methods=['GET', 'POST'])
def add_student():
    if 'user_id' not in session: return redirect(url_for('login'))

    if request.method == 'POST':
        def save_file(field):
            if field not in request.files: return None
            file = request.files[field]
            if file.filename == '': return None
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                return filename
            return None

        new_student = Student(
            roll_number=request.form['roll_number'],
            full_name=request.form['full_name'],
            email=request.form['email'],
            phone_number=request.form['phone_number'],
            course=request.form['course'],
            gender=request.form['gender'],
            father_name=request.form['father_name'],
            mother_name=request.form['mother_name'],
            address=request.form['address'],
            aadhar_number=request.form['aadhar_number'],
            dob=request.form['dob'],
            photo_filename=save_file('photo'),
            hs_marksheet=save_file('hs_marksheet'),
            inter_marksheet=save_file('inter_marksheet')
        )
        db.session.add(new_student)
        db.session.commit()
        flash('Student Added!', 'success')
        return redirect(url_for('show_students'))

    return render_template('add_student.html')

@app.route('/show_students')
def show_students():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    search = request.args.get('search')
    course_filter = request.args.get('course')
    gender_filter = request.args.get('gender')
    title = "All Student Records"

    if search:
        term = f"%{search}%"
        students = Student.query.filter((Student.full_name.like(term)) | (Student.roll_number.like(term))).all()
        title = f"Search Results: {search}"
    elif course_filter:
        students = Student.query.filter_by(course=course_filter).all()
        title = f"Course: {course_filter}"
    elif gender_filter:
        students = Student.query.filter_by(gender=gender_filter).all()
        title = f"List: {gender_filter}"
    else:
        students = Student.query.all()

    return render_template('show_students.html', students=students, title=title)

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_student(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    student = Student.query.get_or_404(id)

    if request.method == 'POST':
        student.roll_number = request.form['roll_number']
        student.full_name = request.form['full_name']
        student.email = request.form['email']
        student.phone_number = request.form['phone_number']
        student.course = request.form['course']
        student.gender = request.form['gender']
        student.father_name = request.form['father_name']
        student.mother_name = request.form['mother_name']
        student.address = request.form['address']
        student.aadhar_number = request.form['aadhar_number']
        student.dob = request.form['dob']

        def update_file(field):
            if field in request.files:
                file = request.files[field]
                if file.filename != '' and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    return filename
            return None

        photo = update_file('photo')
        if photo: student.photo_filename = photo
        
        hs = update_file('hs_marksheet')
        if hs: student.hs_marksheet = hs

        inter = update_file('inter_marksheet')
        if inter: student.inter_marksheet = inter

        db.session.commit()
        flash('Updated!', 'success')
        return redirect(url_for('show_students'))

    return render_template('edit_student.html', student=student)

@app.route('/delete/<int:id>')
def delete_student(id):
    if 'user_id' not in session: return redirect(url_for('login'))
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash('Deleted!', 'success')
    return redirect(url_for('show_students'))

# --- FEE ROUTES ---

@app.route('/add_fee/<int:student_id>', methods=['GET', 'POST'])
def add_fee(student_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    student = Student.query.get_or_404(student_id)

    if request.method == 'POST':
        amount = request.form['amount']
        description = request.form['description']
        new_fee = Fee(amount=amount, description=description, student_id=student.id)
        db.session.add(new_fee)
        db.session.commit()
        flash(f'Fee of Rs.{amount} added!', 'success')
        return redirect(url_for('view_fees', student_id=student.id))

    return render_template('add_fee.html', student=student)

@app.route('/view_fees/<int:student_id>')
def view_fees(student_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    student = Student.query.get_or_404(student_id)
    fees = Fee.query.filter_by(student_id=student_id).all()
    total_paid = sum(fee.amount for fee in fees)
    return render_template('view_fees.html', student=student, fees=fees, total=total_paid)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', debug=True)