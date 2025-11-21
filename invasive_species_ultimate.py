# =======================================================================================
# COMP 4754/6908: Database Systems - Final Project
#
# Project: Invasive Species Monitoring System (ISMS)
# Authors: Selina, Arjun, Sara, and Mehdi
#
# Description:
# An advanced web application for tracking invasive species in Newfoundland.
# Features include Data Visualization (Charts), Geolocation (Maps), and 
# Citizen Science Reporting (Forms).
#
# Technology Stack: Python Flask, SQLAlchemy, SQLite, Chart.js
# =======================================================================================

# --- Core Libraries ---
from flask import Flask, jsonify, request, render_template_string, abort, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, exists, and_, or_, case
from datetime import datetime
from faker import Faker
import random
import sys
import os

# --- Application Configuration ---
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///invasive_species_v2.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'super-secret-key-for-session-management' 
db = SQLAlchemy(app)
fake = Faker()

# =======================================================================================
# SECTION 1: DATABASE MODELS (Enhanced)
# =======================================================================================

class NativeSpecies(db.Model):
    __tablename__ = 'native_species'
    scientific_name = db.Column(db.String(255), primary_key=True)
    common_name = db.Column(db.String(255), nullable=False)
    conservation_status = db.Column(db.String(50))
    economic_value = db.Column(db.String(100))

class Reporter(db.Model):
    __tablename__ = 'reporter'
    reporter_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    affiliation = db.Column(db.String(100), nullable=False)
    contact_info = db.Column(db.String(100))
    reporter_type = db.Column(db.String(50))

class Region(db.Model):
    __tablename__ = 'region'
    region_id = db.Column(db.Integer, primary_key=True)
    region_name = db.Column(db.String(100), nullable=False, unique=True)
    region_type = db.Column(db.String(50))
    nl_zone = db.Column(db.String(50))

class InvasiveSpecies(db.Model):
    __tablename__ = 'invasive_species'
    invasive_scientific_name = db.Column(db.String(255), primary_key=True)
    common_name = db.Column(db.String(255), nullable=False)
    kingdom = db.Column(db.String(50))
    risk_level = db.Column(db.String(20)) 
    spread_rate = db.Column(db.Numeric(5, 2))
    first_record_in_nl = db.Column(db.Date)

class Sighting(db.Model):
    """
    Enhanced Sighting model now includes Geolocation data (Lat/Lon).
    This allows for mapping features in the UI.
    """
    __tablename__ = 'sighting'
    sighting_id = db.Column(db.Integer, primary_key=True)
    observed_date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    count_estimate = db.Column(db.Integer)
    photo_url = db.Column(db.String(255))
    # New Fields for Geolocation
    latitude = db.Column(db.Numeric(9, 6)) 
    longitude = db.Column(db.Numeric(9, 6))
    
    invasive_scientific_name = db.Column(db.String(255), db.ForeignKey('invasive_species.invasive_scientific_name', ondelete='CASCADE'), nullable=False)
    region_id = db.Column(db.Integer, db.ForeignKey('region.region_id', ondelete='CASCADE'), nullable=False)
    reporter_id = db.Column(db.Integer, db.ForeignKey('reporter.reporter_id', ondelete='CASCADE'), nullable=False)

class ArrivalPathway(db.Model):
    __tablename__ = 'arrival_pathway'
    arrival_pathway_id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)

class ControlMethod(db.Model):
    __tablename__ = 'control_method'
    method_name = db.Column(db.String(100), primary_key=True)
    method_type = db.Column(db.String(50))
    cost_estimate = db.Column(db.Numeric(10, 2))
    description = db.Column(db.Text)
    effectiveness_range = db.Column(db.String(50))

class Habitat(db.Model):
    __tablename__ = 'habitat'
    name = db.Column(db.String(100), primary_key=True)
    type = db.Column(db.String(50))
    description = db.Column(db.Text)

class EradicationProject(db.Model):
    __tablename__ = 'eradication_project'
    project_id = db.Column(db.Integer, primary_key=True)
    name_of_project = db.Column(db.String(255), nullable=False)
    objective = db.Column(db.Text)
    status = db.Column(db.String(50))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    lead_organization = db.Column(db.String(100))
    budget_planned = db.Column(db.Numeric(12, 2))
    budget_spent = db.Column(db.Numeric(12, 2))

class YearlyStatus(db.Model):
    __tablename__ = 'yearly_status'
    status_id = db.Column(db.Integer, primary_key=True)
    presence = db.Column(db.Boolean, nullable=False, default=False)
    population = db.Column(db.Integer)
    year = db.Column(db.Integer, nullable=False)
    invasive_scientific_name = db.Column(db.String(255), db.ForeignKey('invasive_species.invasive_scientific_name', ondelete='CASCADE'), nullable=False)
    region_id = db.Column(db.Integer, db.ForeignKey('region.region_id', ondelete='CASCADE'), nullable=False)

# Junction Tables
class SpeciesArrival(db.Model):
    __tablename__ = 'species_arrival'
    invasive_scientific_name = db.Column(db.String(255), db.ForeignKey('invasive_species.invasive_scientific_name', ondelete='CASCADE'), primary_key=True)
    arrival_pathway_id = db.Column(db.Integer, db.ForeignKey('arrival_pathway.arrival_pathway_id', ondelete='CASCADE'), primary_key=True)

class SpeciesControlMethod(db.Model):
    __tablename__ = 'species_control_method'
    invasive_scientific_name = db.Column(db.String(255), db.ForeignKey('invasive_species.invasive_scientific_name', ondelete='CASCADE'), primary_key=True)
    method_name = db.Column(db.String(100), db.ForeignKey('control_method.method_name', ondelete='CASCADE'), primary_key=True)

class SpeciesHabitat(db.Model):
    __tablename__ = 'species_habitat'
    invasive_scientific_name = db.Column(db.String(255), db.ForeignKey('invasive_species.invasive_scientific_name', ondelete='CASCADE'), primary_key=True)
    name = db.Column(db.String(100), db.ForeignKey('habitat.name', ondelete='CASCADE'), primary_key=True)

class MethodProject(db.Model):
    __tablename__ = 'method_project'
    project_id = db.Column(db.Integer, db.ForeignKey('eradication_project.project_id', ondelete='CASCADE'), primary_key=True)
    method_name = db.Column(db.String(100), db.ForeignKey('control_method.method_name', ondelete='CASCADE'), primary_key=True)

class SpeciesRegion(db.Model):
    __tablename__ = 'species_region'
    invasive_scientific_name = db.Column(db.String(255), db.ForeignKey('invasive_species.invasive_scientific_name', ondelete='CASCADE'), primary_key=True)
    region_id = db.Column(db.Integer, db.ForeignKey('region.region_id', ondelete='CASCADE'), primary_key=True)

class Impact(db.Model):
    __tablename__ = 'impact'
    invasive_scientific_name = db.Column(db.String(255), db.ForeignKey('invasive_species.invasive_scientific_name', ondelete='CASCADE'), primary_key=True)
    scientific_name = db.Column(db.String(255), db.ForeignKey('native_species.scientific_name', ondelete='CASCADE'), primary_key=True)

class ProjectRegion(db.Model):
    __tablename__ = 'project_region'
    project_id = db.Column(db.Integer, db.ForeignKey('eradication_project.project_id', ondelete='CASCADE'), primary_key=True)
    region_id = db.Column(db.Integer, db.ForeignKey('region.region_id', ondelete='CASCADE'), primary_key=True)

class SpeciesProject(db.Model):
    __tablename__ = 'species_project'
    invasive_scientific_name = db.Column(db.String(255), db.ForeignKey('invasive_species.invasive_scientific_name', ondelete='CASCADE'), primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('eradication_project.project_id', ondelete='CASCADE'), primary_key=True)


# =======================================================================================
# SECTION 2: ENHANCED SEEDING (With Geolocation)
# =======================================================================================

def seed_database():
    print("Seeding database with Enhanced Dataset (including Geolocation)...")

    # 1. Core Data
    db.session.add(NativeSpecies(scientific_name='Salmo salar', common_name='Atlantic Salmon', conservation_status='Endangered'))
    db.session.add(NativeSpecies(scientific_name='Gadus morhua', common_name='Atlantic Cod', conservation_status='Vulnerable'))
    
    # Regions
    regions = ['Avalon Peninsula', 'Burin Peninsula', 'Gros Morne', 'Terra Nova', 'Bonavista', 'Twillingate', 'Fogo Island', 'Labrador South']
    for i, r_name in enumerate(regions, 1):
        db.session.add(Region(region_id=i, region_name=r_name, region_type='Mixed', nl_zone='NL'))

    db.session.add(Reporter(reporter_id=1, name='DFO Field Team', affiliation='Government', reporter_type='Agency'))
    db.session.add(Reporter(reporter_id=2, name='Citizen Science Group', affiliation='Public', reporter_type='Volunteer'))
    
    db.session.add(ControlMethod(method_name='Manual Removal', method_type='Mechanical', cost_estimate=2500.00))
    db.session.add(ControlMethod(method_name='Chemical Treatment', method_type='Chemical', cost_estimate=10000.00))

    # 2. Species (Hand-Crafted & Edge Cases)
    species_data = [
        {'invasive_scientific_name': 'Carcinus maenas', 'common_name': 'European Green Crab', 'risk_level': 'high', 'spread_rate': 15.5, 'first_record_in_nl': datetime(2007,6,15)},
        {'invasive_scientific_name': 'Codium fragile', 'common_name': 'Oyster Thief', 'risk_level': 'medium', 'spread_rate': 8.3, 'first_record_in_nl': datetime(1989,7,10)},
        {'invasive_scientific_name': 'Botrylloides violaceus', 'common_name': 'Violet Tunicate', 'risk_level': 'high', 'spread_rate': 18.75, 'first_record_in_nl': datetime(2001,9,8)},
        {'invasive_scientific_name': 'Didemnum vexillum', 'common_name': 'Sea Vomit', 'risk_level': 'high', 'spread_rate': 40.0, 'first_record_in_nl': datetime(2022,5,20)}, # Edge case
        {'invasive_scientific_name': 'Littorina littorea', 'common_name': 'Common Periwinkle', 'risk_level': 'low', 'spread_rate': 2.0, 'first_record_in_nl': datetime(1860,1,1)}
    ]
    for s in species_data:
        db.session.add(InvasiveSpecies(**s))
    
    db.session.commit()

    # 3. Sightings with REALISTIC COORDINATES (Near Newfoundland)
    # Newfoundland Lat/Lon roughly: 46.5 to 51.5 N, 52.5 to 59.5 W
    all_species = InvasiveSpecies.query.all()
    for i in range(1, 121):
        db.session.add(Sighting(
            sighting_id=i,
            observed_date=fake.date_between(start_date='-3y', end_date='today'),
            count_estimate=random.randint(1, 100),
            invasive_scientific_name=random.choice(all_species).invasive_scientific_name,
            region_id=random.randint(1, len(regions)),
            reporter_id=random.choice([1, 2]),
            latitude=random.uniform(46.6, 51.0),  # Realistic NL Lat
            longitude=random.uniform(-59.0, -53.0) # Realistic NL Lon
        ))

    # 4. Projects
    for i in range(1, 11):
        db.session.add(EradicationProject(
            project_id=i,
            name_of_project=f"Operation {fake.word().title()}",
            objective="Control population spread in coastal areas.",
            status=random.choice(['active', 'completed', 'planned']),
            start_date=fake.date_this_decade(),
            budget_planned=random.randint(10000, 50000)
        ))
    
    # 5. Link Controls (Query 1 setup)
    target_species = InvasiveSpecies.query.filter(InvasiveSpecies.risk_level != 'high').all()
    target_species.append(InvasiveSpecies.query.filter_by(common_name='European Green Crab').first())
    
    for s in target_species:
        if s:
            db.session.add(SpeciesControlMethod(invasive_scientific_name=s.invasive_scientific_name, method_name='Manual Removal'))

    db.session.commit()
    print("Database seeded with Enhanced Geolocation Data.")


# =======================================================================================
# SECTION 3: MODERN UI & ROUTES
# =======================================================================================

@app.route('/')
def home_page():
    """
    Enhanced Dashboard with Chart.js Visualization and Analytical Queries.
    """
    stats = {
        'total_species': InvasiveSpecies.query.count(),
        'total_sightings': Sighting.query.count(),
        'active_projects': EradicationProject.query.filter_by(status='active').count(),
        'high_risk': InvasiveSpecies.query.filter_by(risk_level='high').count(),
        'medium_risk': InvasiveSpecies.query.filter_by(risk_level='medium').count(),
        'low_risk': InvasiveSpecies.query.filter_by(risk_level='low').count(),
    }
    
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>ISMS Dashboard</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            :root { --primary: #2c7a7b; --bg: #e6fffa; --glass: rgba(255, 255, 255, 0.8); }
            body { font-family: 'Segoe UI', sans-serif; background: linear-gradient(135deg, #e6fffa 0%, #b2f5ea 100%); margin: 0; padding: 20px; color: #2d3748; }
            .container { max-width: 1200px; margin: 0 auto; }
            
            /* Glassmorphism Cards */
            .glass-card {
                background: var(--glass);
                backdrop-filter: blur(10px);
                border-radius: 16px;
                border: 1px solid rgba(255, 255, 255, 0.3);
                padding: 24px;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
                margin-bottom: 24px;
            }

            h1 { color: #234e52; font-weight: 800; margin-bottom: 24px; text-align: center; text-shadow: 1px 1px 2px rgba(0,0,0,0.1); }
            h2 { color: #285e61; border-bottom: 2px solid #38b2ac; padding-bottom: 8px; margin-top: 0; }

            .grid-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }
            .stat-box { background: #38b2ac; color: white; padding: 20px; border-radius: 12px; text-align: center; transition: transform 0.2s; }
            .stat-box:hover { transform: translateY(-5px); background: #319795; }
            .stat-box h3 { font-size: 2.5rem; margin: 0; }

            .action-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; }
            .btn-link { 
                display: block; background: white; padding: 15px; text-align: center; 
                text-decoration: none; color: #2c7a7b; font-weight: bold; font-size: 1.05rem;
                border-radius: 12px; border: 1px solid #b2f5ea; transition: all 0.3s;
            }
            .btn-link:hover { background: #2c7a7b; color: white; box-shadow: 0 10px 15px rgba(0,0,0,0.1); }

            /* Query Links Grid */
            .query-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 15px; }
            .query-link {
                display: block; background: rgba(255,255,255,0.6); padding: 12px 15px;
                text-decoration: none; color: #285e61; border-left: 4px solid #38b2ac;
                border-radius: 8px; transition: background 0.3s; font-size: 0.95rem;
            }
            .query-link:hover { background: white; padding-left: 20px; }

            .chart-container { position: relative; height: 300px; width: 100%; display: flex; justify-content: center; }
            footer { text-align: center; margin-top: 40px; font-size: 0.9rem; color: #718096; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🌿 Invasive Species Monitoring System</h1>
            
            <div class="grid-stats">
                <div class="stat-box"><h3>{{ stats.total_species }}</h3><p>Species</p></div>
                <div class="stat-box"><h3>{{ stats.total_sightings }}</h3><p>Sightings</p></div>
                <div class="stat-box"><h3>{{ stats.active_projects }}</h3><p>Projects</p></div>
                <div class="stat-box" style="background: #e53e3e;"><h3>{{ stats.high_risk }}</h3><p>High Risk</p></div>
            </div>

            <div class="glass-card">
                <h2>📊 Live Risk Analysis</h2>
                <div class="chart-container">
                    <canvas id="riskChart"></canvas>
                </div>
            </div>

            <div class="glass-card">
                <h2>🚀 Quick Actions</h2>
                <div class="action-grid">
                    <a href="/web/species" class="btn-link">🔍 Search Species</a>
                    <a href="/web/sightings" class="btn-link">🗺️ Sightings Map Log</a>
                    <a href="/web/report" class="btn-link">📝 Report Sighting</a>
                    <a href="/web/projects" class="btn-link">📂 Project Directory</a>
                </div>
            </div>

            <div class="glass-card">
                <h2>🧠 Analytical Queries (JSON API)</h2>
                <div class="query-grid">
                    <a href="/api/queries/1" target="_blank" class="query-link">🔹 Q1: High-Risk Species with No Control</a>
                    <a href="/api/queries/2" target="_blank" class="query-link">🔹 Q2: Sightings Count by Region & Risk</a>
                    <a href="/api/queries/3" target="_blank" class="query-link">🔹 Q3: Projects using 'Manual Removal'</a>
                    <a href="/api/queries/4" target="_blank" class="query-link">🔹 Q4: Regions with Species but No Projects</a>
                    <a href="/api/queries/5" target="_blank" class="query-link">🔹 Q5: Native Species Impacted by High-Risk</a>
                    <a href="/api/queries/6" target="_blank" class="query-link">🔹 Q6: Population Trends (Green Crab)</a>
                </div>
            </div>
            
            <footer>
                System Developed by Selina, Arjun, Sara, and Mehdi (COMP 4754/6908)
            </footer>
        </div>

        <script>
            const ctx = document.getElementById('riskChart').getContext('2d');
            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: ['High Risk', 'Medium Risk', 'Low Risk'],
                    datasets: [{
                        data: [{{ stats.high_risk }}, {{ stats.medium_risk }}, {{ stats.low_risk }}],
                        backgroundColor: ['#fc8181', '#f6ad55', '#68d391'],
                        borderWidth: 0
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false }
            });
        </script>
    </body>
    </html>
    """
    return render_template_string(html, stats=stats)
@app.route('/web/species')
def species_list_page():
    """Searchable Species List."""
    search = request.args.get('search', '')
    query = InvasiveSpecies.query
    if search:
        query = query.filter(InvasiveSpecies.common_name.ilike(f"%{search}%"))
    
    species = query.order_by(InvasiveSpecies.common_name).all()
    
    html = """
    <!DOCTYPE html>
    <html><head><title>Species</title>
    <style>
        body { font-family: sans-serif; background: #f7fafc; padding: 30px; }
        .container { max-width: 800px; margin: auto; }
        .card { background: white; padding: 15px; margin-bottom: 10px; border-radius: 8px; border-left: 5px solid #cbd5e0; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
        .high { border-left-color: #fc8181; } .medium { border-left-color: #f6ad55; } .low { border-left-color: #68d391; }
        input { padding: 10px; width: 70%; border-radius: 5px; border: 1px solid #ccc; }
        button { padding: 10px 20px; background: #319795; color: white; border: none; border-radius: 5px; cursor: pointer; }
        a { text-decoration: none; color: inherit; }
    </style>
    </head><body>
    <div class="container">
        <a href="/" style="color: #319795; font-weight: bold;">&larr; Dashboard</a>
        <h2>Species Directory</h2>
        <form style="margin-bottom: 20px;">
            <input type="text" name="search" placeholder="Search by name..." value="{{ search }}">
            <button type="submit">Filter</button>
        </form>
        {% for s in species %}
        <div class="card {{ s.risk_level }}">
            <h3>{{ s.common_name }} <span style="font-size:0.8em; color:gray;">({{ s.invasive_scientific_name }})</span></h3>
            <p>Risk Level: <strong>{{ s.risk_level|upper }}</strong> | Spread: {{ s.spread_rate }} km/yr</p>
        </div>
        {% endfor %}
    </div></body></html>
    """
    return render_template_string(html, species=species, search=search)

@app.route('/web/sightings')
def sightings_list_page():
    """Sightings with Map Links."""
    sightings = db.session.query(Sighting, InvasiveSpecies.common_name, Region.region_name).join(InvasiveSpecies).join(Region).order_by(Sighting.observed_date.desc()).limit(50).all()
    
    html = """
    <!DOCTYPE html>
    <html><head><title>Sightings Log</title>
    <style>
        body { font-family: sans-serif; background: #f7fafc; padding: 30px; }
        table { width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.05); }
        th, td { padding: 15px; text-align: left; border-bottom: 1px solid #e2e8f0; }
        th { background: #319795; color: white; }
        .map-btn { background: #4299e1; color: white; padding: 5px 10px; text-decoration: none; border-radius: 4px; font-size: 0.8rem; }
        .map-btn:hover { background: #3182ce; }
    </style>
    </head><body>
    <div style="max-width: 1000px; margin: auto;">
        <a href="/" style="color: #319795; font-weight: bold; text-decoration:none;">&larr; Dashboard</a>
        <h2>👁️ Recent Sightings Log</h2>
        <table>
            <tr><th>Date</th><th>Species</th><th>Region</th><th>Count</th><th>Location</th></tr>
            {% for s, s_name, r_name in sightings %}
            <tr>
                <td>{{ s.observed_date.strftime('%Y-%m-%d') }}</td>
                <td>{{ s_name }}</td>
                <td>{{ r_name }}</td>
                <td>{{ s.count_estimate }}</td>
                <td>
                    {% if s.latitude and s.longitude %}
                    <a href="https://www.google.com/maps/search/?api=1&query={{ s.latitude }},{{ s.longitude }}" target="_blank" class="map-btn">View Map 📍</a>
                    {% else %}
                    N/A
                    {% endif %}
                </td>
            </tr>
            {% endfor %}
        </table>
    </div></body></html>
    """
    return render_template_string(html, sightings=sightings)

@app.route('/web/report', methods=['GET', 'POST'])
def report_sighting_page():
    """
    Citizen Science Reporting Form.
    Allows users to ADD data to the database (CRUD - Create).
    """
    if request.method == 'POST':
        # Basic handling of form submission
        new_sighting = Sighting(
            observed_date=datetime.now(),
            invasive_scientific_name=request.form['species'],
            region_id=int(request.form['region']),
            reporter_id=2, # Default to Citizen Group
            count_estimate=int(request.form['count']),
            latitude=float(request.form['lat']),
            longitude=float(request.form['lon'])
        )
        db.session.add(new_sighting)
        db.session.commit()
        return redirect('/web/sightings')

    # Get lists for dropdowns
    species_list = InvasiveSpecies.query.all()
    region_list = Region.query.all()
    
    html = """
    <!DOCTYPE html>
    <html><head><title>Report Sighting</title>
    <style>
        body { font-family: sans-serif; background: #f7fafc; padding: 40px; display: flex; justify-content: center; }
        .form-card { background: white; padding: 30px; border-radius: 12px; box-shadow: 0 10px 15px rgba(0,0,0,0.1); width: 400px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; color: #4a5568; }
        select, input { width: 100%; padding: 10px; margin-bottom: 15px; border: 1px solid #cbd5e0; border-radius: 6px; box-sizing: border-box; }
        button { width: 100%; padding: 12px; background: #319795; color: white; border: none; border-radius: 6px; font-size: 1rem; cursor: pointer; }
        button:hover { background: #285e61; }
    </style>
    </head><body>
    <div class="form-card">
        <h2 style="color: #2c7a7b; text-align: center;">📝 Report Sighting</h2>
        <form method="POST">
            <label>Species Observed</label>
            <select name="species" required>
                {% for s in species %}
                <option value="{{ s.invasive_scientific_name }}">{{ s.common_name }}</option>
                {% endfor %}
            </select>

            <label>Region</label>
            <select name="region" required>
                {% for r in regions %}
                <option value="{{ r.region_id }}">{{ r.region_name }}</option>
                {% endfor %}
            </select>

            <label>Estimated Count</label>
            <input type="number" name="count" min="1" value="1" required>

            <div style="display: flex; gap: 10px;">
                <div style="flex:1;">
                    <label>Latitude</label>
                    <input type="text" name="lat" value="47.5615" required>
                </div>
                <div style="flex:1;">
                    <label>Longitude</label>
                    <input type="text" name="lon" value="-52.7126" required>
                </div>
            </div>

            <button type="submit">Submit Report</button>
        </form>
        <p style="text-align: center; margin-top: 15px;"><a href="/" style="color: #718096; text-decoration: none;">Cancel</a></p>
    </div></body></html>
    """
    return render_template_string(html, species=species_list, regions=region_list)

@app.route('/web/projects')
def projects_list_page():
    """List Projects."""
    projects = EradicationProject.query.all()
    html = """
    <!DOCTYPE html>
    <html><head><title>Projects</title>
    <style>
        body { font-family: sans-serif; background: #f7fafc; padding: 30px; }
        .container { max-width: 900px; margin: auto; display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
        .p-card { background: white; padding: 20px; border-radius: 8px; border-top: 5px solid #319795; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
        .status { display: inline-block; padding: 4px 8px; border-radius: 12px; font-size: 0.8rem; font-weight: bold; }
        .active { background: #c6f6d5; color: #22543d; }
        .completed { background: #bee3f8; color: #2a4365; }
    </style>
    </head><body>
    <h2 style="text-align:center; color: #2c7a7b;">Eradication Projects</h2>
    <p style="text-align:center;"><a href="/" style="color:gray;">Back to Dashboard</a></p>
    <div class="container">
        {% for p in projects %}
        <div class="p-card">
            <h3>{{ p.name_of_project }}</h3>
            <span class="status {{ p.status }}">{{ p.status|upper }}</span>
            <p>{{ p.objective }}</p>
            <p><strong>Budget:</strong> ${{ p.budget_planned }}</p>
        </div>
        {% endfor %}
    </div></body></html>
    """
    return render_template_string(html, projects=projects)

# =======================================================================================
# SECTION 4: API ROUTES (Required Analytical Queries)
# =======================================================================================

@app.route('/api/queries/1')
def query1():
    """Q1: High-risk species with no assigned control method."""
    sub = db.session.query(SpeciesControlMethod.invasive_scientific_name)
    res = InvasiveSpecies.query.filter(InvasiveSpecies.risk_level == 'high', ~InvasiveSpecies.invasive_scientific_name.in_(sub)).all()
    return jsonify([{'name': r.common_name, 'scientific_name': r.invasive_scientific_name} for r in res])

@app.route('/api/queries/2')
def query2():
    """Q2: Sightings per region grouped by risk."""
    res = db.session.query(Region.region_name, InvasiveSpecies.risk_level, func.count(Sighting.sighting_id))\
        .join(Sighting).join(InvasiveSpecies).group_by(Region.region_name, InvasiveSpecies.risk_level).all()
    return jsonify([{'region': r[0], 'risk': r[1], 'count': r[2]} for r in res])

@app.route('/api/queries/3')
def query3():
    """Q3: Projects using 'Manual Removal'."""
    res = db.session.query(EradicationProject).join(MethodProject).filter(MethodProject.method_name == 'Manual Removal').all()
    return jsonify([{'project': p.name_of_project, 'status': p.status} for p in res])

@app.route('/api/queries/4')
def query4():
    """Q4: Regions with confirmed sightings but NO active projects."""
    # 1. Get regions with active projects
    active_regions = db.session.query(ProjectRegion.region_id).join(EradicationProject).filter(EradicationProject.status == 'active')
    # 2. Get regions that actually have invasive species sightings
    regions_with_sightings = db.session.query(Sighting.region_id).distinct()
    # 3. Find regions in (2) but NOT in (1)
    regions = Region.query.filter(Region.region_id.in_(regions_with_sightings), ~Region.region_id.in_(active_regions)).all()
    return jsonify([{'region': r.region_name} for r in regions])

@app.route('/api/queries/5')
def query5():
    """Q5: Native species impacted by high-risk invasives."""
    res = db.session.query(NativeSpecies.common_name, func.count(Impact.invasive_scientific_name))\
        .join(Impact).join(InvasiveSpecies).filter(InvasiveSpecies.risk_level == 'high')\
        .group_by(NativeSpecies.common_name).order_by(func.count(Impact.invasive_scientific_name).desc()).all()
    return jsonify([{'native_species': r[0], 'threat_count': r[1]} for r in res])

@app.route('/api/queries/6')
def query6():
    """Q6: Population trend (sightings count by year)."""
    species_name = request.args.get('species', 'Carcinus maenas')
    res = db.session.query(func.strftime('%Y', Sighting.observed_date).label('year'), func.count(Sighting.sighting_id))\
        .filter(Sighting.invasive_scientific_name == species_name).group_by('year').order_by('year').all()
    return jsonify([{'year': r[0], 'total_population': r[1]} for r in res])
# =======================================================================================
# CLI SETUP
# =======================================================================================

def setup_database():
    if os.path.exists('invasive_species_v2.db'):
        os.remove('invasive_species_v2.db')
    with app.app_context():
        db.create_all()
        seed_database()
    print("Setup Complete.")

def run_server():
    app.run(debug=True, host='0.0.0.0', port=5000)

if __name__ == '__main__':
    if len(sys.argv) > 1:
        if sys.argv[1] == '--setup': setup_database()
        elif sys.argv[1] == '--run': run_server()
    else:
        print("Usage: python invasive_species_ultimate.py [--setup | --run]")
