import os
from datetime import datetime
from functools import wraps
from werkzeug.utils import secure_filename
from werkzeug.exceptions import HTTPException
from sqlalchemy.exc import IntegrityError
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, send_from_directory, jsonify
)
from database import engine, Base, SessionLocal
from models import Case, Evidence, CaseEvidence, User

app = Flask(__name__)
app.secret_key = 'super-secret-casevault-key-change-in-production'

UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
Base.metadata.create_all(bind=engine)

@app.teardown_appcontext
def remove_session(exception=None):
    SessionLocal.remove()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def wants_json():
    if request.is_json:
        return True
    best = request.accept_mimetypes.best_match(['application/json', 'text/html'])
    return best == 'application/json' and request.accept_mimetypes[best] > request.accept_mimetypes['text/html']

def get_form_or_json():
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form

def current_user(db):
    user_id = session.get('user_id')
    if not user_id:
        return None
    return db.query(User).filter_by(id=user_id).first()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if wants_json():
                return jsonify({'error': 'Unauthorized. Please log in.'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def parse_date(date_str):
    return datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else None

def owns_case(case, user):

    if case is None or user is None:
        return False
    return case.lead_investigator == user.name

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = get_form_or_json()
        name = (data.get('name') or '').strip()
        badge_number = (data.get('badge_number') or '').strip()
        email = (data.get('email') or '').strip()
        password = data.get('password') or ''

        if not name or not badge_number or not email or not password:
            message = 'All fields are required.'
            if wants_json():
                return jsonify({'error': message}), 400
            return render_template('register.html', error=message), 400

        db = SessionLocal()
        existing = db.query(User).filter(
            (User.badge_number == badge_number) | (User.email == email)
        ).first()
        if existing:
            message = 'A user with that badge number or email already exists.'
            if wants_json():
                return jsonify({'error': message}), 409
            return render_template('register.html', error=message), 409

        user = User(name=name, badge_number=badge_number, email=email)
        user.set_password(password)

        try:
            db.add(user)
            db.commit()
        except IntegrityError:
            db.rollback()
            message = 'A user with that badge number or email already exists.'
            if wants_json():
                return jsonify({'error': message}), 409
            return render_template('register.html', error=message), 409

        if wants_json():
            return jsonify({'id': user.id, 'name': user.name, 'email': user.email}), 201
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        data = get_form_or_json()
        identity = data.get('identity')
        password = data.get('password')
        db = SessionLocal()

        user = db.query(User).filter(
            (User.badge_number == identity) | (User.email == identity)
        ).first()

        if user and user.check_password(password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            if wants_json():
                return jsonify({'id': user.id, 'name': user.name, 'email': user.email}), 200
            return redirect(url_for('index'))

        error = 'Invalid Badge Number/Email or Password.'
        if wants_json():
            return jsonify({'error': error}), 401

    return render_template('login.html', error=error)

@app.route('/check_session', methods=['GET'])
def check_session():
    db = SessionLocal()
    user = current_user(db)
    if not user:
        return jsonify({'error': 'Not logged in.'}), 401
    return jsonify({
        'id': user.id,
        'name': user.name,
        'email': user.email,
        'badge_number': user.badge_number,
        'role': user.role,
    }), 200

@app.route('/logout', methods=['GET', 'POST'])
def logout():
    session.clear()
    if wants_json():
        return jsonify({'message': 'Logged out.'}), 204
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    db = SessionLocal()
    user = current_user(db)

    query = db.query(Case).filter(Case.lead_investigator == user.name)

    try:
        page = max(int(request.args.get('page', 1)), 1)
    except ValueError:
        page = 1
    try:
        per_page = min(max(int(request.args.get('per_page', 6)), 1), 50)
    except ValueError:
        per_page = 6

    total = query.count()
    total_pages = max((total + per_page - 1) // per_page, 1)
    page = min(page, total_pages)

    cases = (
        query.order_by(Case.opened_date.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    if wants_json():
        return jsonify({
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': total_pages,
            'cases': [
                {
                    'id': c.id, 'case_number': c.case_number, 'title': c.title,
                    'crime_type': c.crime_type, 'status': c.status,
                    'opened_date': c.opened_date.isoformat() if c.opened_date else None,
                    'lead_investigator': c.lead_investigator,
                }
                for c in cases
            ],
        }), 200

    return render_template(
        'cases.html', cases=cases,
        page=page, per_page=per_page, total=total, total_pages=total_pages,
    )

@app.route('/cases/create', methods=['POST'])
@login_required
def create_case():
    db = SessionLocal()
    data = get_form_or_json()
    new_case = Case(
        case_number=data.get('case_number'),
        title=data.get('title'),
        crime_type=data.get('crime_type'),
        status=data.get('status'),
        opened_date=parse_date(data.get('opened_date')),
        lead_investigator=session.get('user_name', data.get('lead_investigator')),
    )
    try:
        db.add(new_case)
        db.commit()
    except IntegrityError:
        db.rollback()
        message = 'A case with that case number already exists.'
        if wants_json():
            return jsonify({'error': message}), 409
        return redirect(url_for('index'))

    if wants_json():
        return jsonify({'id': new_case.id, 'case_number': new_case.case_number}), 201
    return redirect(url_for('index'))

@app.route('/cases/<int:id>')
@login_required
def case_detail(id):
    db = SessionLocal()
    case = db.query(Case).filter_by(id=id).first()
    if case is None:
        if wants_json():
            return jsonify({'error': 'Case not found.'}), 404
        return redirect(url_for('index'))

    user = current_user(db)
    if not owns_case(case, user):
        if wants_json():
            return jsonify({'error': 'You do not have access to this case.'}), 403
        return redirect(url_for('index'))

    if wants_json():
        return jsonify({
            'id': case.id, 'case_number': case.case_number, 'title': case.title,
            'crime_type': case.crime_type, 'status': case.status,
            'opened_date': case.opened_date.isoformat() if case.opened_date else None,
            'lead_investigator': case.lead_investigator,
            'evidence': [
                {
                    'id': ce.evidence.id, 'name': ce.evidence.name,
                    'evidence_type': ce.evidence.evidence_type,
                    'description': ce.evidence.description,
                    'found_location': ce.found_location,
                    'importance': ce.importance,
                    'confidence_score': ce.confidence_score,
                    'collected_date': ce.collected_date.isoformat() if ce.collected_date else None,
                }
                for ce in case.case_evidences
            ],
        }), 200

    return render_template('case_detail.html', case=case)

@app.route('/cases/<int:id>/update', methods=['POST', 'PATCH'])
@login_required
def update_case(id):
    db = SessionLocal()
    case = db.query(Case).filter_by(id=id).first()
    if case is None:
        return jsonify({'error': 'Case not found.'}), 404

    user = current_user(db)
    if not owns_case(case, user):
        return jsonify({'error': 'You do not have access to this case.'}), 403

    data = get_form_or_json()
    for field in ('title', 'crime_type', 'status'):
        if data.get(field):
            setattr(case, field, data[field])
    if data.get('opened_date'):
        case.opened_date = parse_date(data['opened_date'])

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return jsonify({'error': 'Could not update case.'}), 400

    if wants_json():
        return jsonify({'id': case.id, 'title': case.title, 'status': case.status}), 200
    return redirect(url_for('case_detail', id=id))

@app.route('/cases/<int:id>/delete', methods=['POST', 'DELETE'])
@login_required
def delete_case(id):

    db = SessionLocal()
    case = db.query(Case).filter_by(id=id).first()
    if case is None:
        if wants_json():
            return jsonify({'error': 'Case not found.'}), 404
        return redirect(url_for('index'))

    user = current_user(db)
    if not owns_case(case, user):
        if wants_json():
            return jsonify({'error': 'You do not have access to this case.'}), 403
        return redirect(url_for('index'))

    db.delete(case)
    db.commit()

    if wants_json():
        return jsonify({'message': 'Case deleted.'}), 204
    return redirect(url_for('index'))


@app.route('/cases/<int:id>/add-evidence', methods=['POST'])
@login_required
def add_evidence_to_case(id):
    db = SessionLocal()
    case = db.query(Case).filter_by(id=id).first()
    if case is None:
        if wants_json():
            return jsonify({'error': 'Case not found.'}), 404
        return redirect(url_for('index'))

    user = current_user(db)
    if not owns_case(case, user):
        if wants_json():
            return jsonify({'error': 'You do not have access to this case.'}), 403
        return redirect(url_for('index'))

    filename = None
    if 'evidence_image' in request.files:
        file = request.files['evidence_image']
        if file and file.filename != '' and allowed_file(file.filename):
            filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    data = get_form_or_json()

    try:
        evidence = Evidence(
            name=data.get('name'),
            evidence_type=data.get('evidence_type'),
            description=data.get('description'),
            image_filename=filename,
            secured=True,
        )
        db.add(evidence)
        db.commit()
    except ValueError as e:
        db.rollback()
        if wants_json():
            return jsonify({'error': str(e)}), 400
        return redirect(url_for('case_detail', id=id))

    association = CaseEvidence(
        case_id=case.id,
        evidence_id=evidence.id,
        importance=data.get('importance'),
        found_location=data.get('found_location'),
        confidence_score=int(data.get('confidence_score', 0) or 0),
        collected_date=parse_date(data.get('collected_date')),
    )
    db.add(association)
    db.commit()

    if wants_json():
        return jsonify({'id': evidence.id, 'name': evidence.name}), 201
    return redirect(url_for('case_detail', id=id))


@app.route('/evidence/<int:evidence_id>/update', methods=['POST', 'PATCH'])
@login_required
def update_evidence(evidence_id):
    db = SessionLocal()
    evidence = db.query(Evidence).filter_by(id=evidence_id).first()
    if evidence is None:
        return jsonify({'error': 'Evidence not found.'}), 404

    user = current_user(db)
    linked_cases = [ce.case for ce in evidence.case_evidences]
    if linked_cases and not any(owns_case(c, user) for c in linked_cases):
        return jsonify({'error': 'You do not have access to this evidence.'}), 403

    data = get_form_or_json()
    for field in ('name', 'evidence_type', 'description'):
        if data.get(field) is not None:
            setattr(evidence, field, data[field])

    try:
        db.commit()
    except ValueError as e:
        db.rollback()
        return jsonify({'error': str(e)}), 400

    return jsonify({'id': evidence.id, 'name': evidence.name}), 200

@app.route('/evidence/<int:evidence_id>/delete', methods=['POST', 'DELETE'])
@login_required
def delete_evidence(evidence_id):
    db = SessionLocal()
    evidence = db.query(Evidence).filter_by(id=evidence_id).first()
    if evidence is None:
        return jsonify({'error': 'Evidence not found.'}), 404

    user = current_user(db)
    linked_cases = [ce.case for ce in evidence.case_evidences]
    if linked_cases and not any(owns_case(c, user) for c in linked_cases):
        return jsonify({'error': 'You do not have access to this evidence.'}), 403

    db.delete(evidence)
    db.commit()
    return jsonify({'message': 'Evidence deleted.'}), 204

@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.errorhandler(HTTPException)
def handle_http_exception(e):
    if wants_json():
        return jsonify({'error': e.description}), e.code
    return e

if __name__ == '__main__':
    app.run(port=5555, debug=True)
