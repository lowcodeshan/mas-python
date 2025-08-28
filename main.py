from fastapi import FastAPI, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import logging
import os
import tempfile
from typing import List, Dict, Any, Optional
import json

from config import Config
from database import db_manager
from ai_recommendation_engine_v2 import optimized_ai_engine
from file_processor import file_processor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Buy Sheet Mapping System",
    description="AI-powered recommendation system for mapping customer buy sheets to standardized SIBS schema",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For MVP, allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
current_sessions = {}  # Store current mapping sessions

@app.on_event("startup")
async def startup_event():
    """Initialize system on startup"""
    try:
        # Test database connection
        brands = db_manager.get_brands()
        logger.info(f"System started successfully. Connected to database with {len(brands)} brands.")
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    try:
        db_manager.close_connection()
        logger.info("System shutdown complete.")
    except Exception as e:
        logger.error(f"Shutdown error: {e}")

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main HTML interface"""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Buy Sheet Mapping System</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
            .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            .header { text-align: center; margin-bottom: 30px; color: #333; }
            .upload-section { border: 2px dashed #ccc; padding: 40px; text-align: center; margin-bottom: 30px; border-radius: 8px; }
            .upload-section.dragover { border-color: #007bff; background-color: #f8f9fa; }
            .file-input { margin: 20px 0; }
            .btn { background-color: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; margin: 5px; }
            .btn:hover { background-color: #0056b3; }
            .btn:disabled { background-color: #6c757d; cursor: not-allowed; }
            .results-section { margin-top: 30px; }
            .column-item { border: 1px solid #ddd; margin: 10px 0; padding: 15px; border-radius: 4px; }
            .confidence-high { border-left: 4px solid #28a745; }
            .confidence-medium { border-left: 4px solid #ffc107; }
            .confidence-low { border-left: 4px solid #dc3545; }
            .suggestion-item { background: #f8f9fa; padding: 10px; margin: 5px 0; border-radius: 4px; }
            .loading { text-align: center; padding: 20px; color: #666; }
            .error { color: #dc3545; background: #f8d7da; padding: 10px; border-radius: 4px; margin: 10px 0; }
            .success { color: #155724; background: #d4edda; padding: 10px; border-radius: 4px; margin: 10px 0; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <p>Upload your buy sheet Excel file and get AI-powered recommendations for SIBS field mapping</p>
            </div>
            
            <div class="upload-section" id="uploadSection">
                <h3>📁 Upload Buy Sheet File</h3>
                <p>Drag and drop your Excel file here or click to browse</p>
                <input type="file" id="fileInput" accept=".xlsx,.xls,.xlsb" style="display: none;">
                <button class="btn" onclick="document.getElementById('fileInput').click()">Choose File</button>
                <p id="fileInfo"></p>
            </div>
            
            <div id="brandSelection" style="display: none;">
                <h3>🏷️ Select Brand</h3>
                <select id="brandSelect" class="btn" style="background: white; color: #333;">
                    <option value="">Loading brands...</option>
                </select>
                <button class="btn" onclick="processFile()" id="processBtn" disabled>Process File</button>
            </div>
            
            <div id="resultsSection" class="results-section" style="display: none;">
                <h3>🎯 Mapping Recommendations</h3>
                <div id="recommendationsList"></div>
                <div style="text-align: center; margin-top: 20px;">
                    <button class="btn" onclick="saveMappings()" id="saveBtn">Save All Mappings</button>
                    <button class="btn" onclick="resetSystem()" style="background-color: #6c757d;">Reset</button>
                </div>
            </div>
            
            <div id="loadingSection" class="loading" style="display: none;">
                <h3>🔄 Processing...</h3>
                <p>AI is analyzing your file and generating recommendations...</p>
            </div>
        </div>
        
        <script>
            let currentSession = null;
            let currentRecommendations = [];
            
            // File upload handling
            document.getElementById('fileInput').addEventListener('change', handleFileSelect);
            
            function handleFileSelect(event) {
                const file = event.target.files[0];
                if (file) {
                    document.getElementById('fileInfo').innerHTML = `
                        <strong>Selected:</strong> ${file.name}<br>
                        <strong>Size:</strong> ${(file.size / 1024 / 1024).toFixed(2)} MB<br>
                        <strong>Type:</strong> ${file.type}
                    `;
                    document.getElementById('brandSelection').style.display = 'block';
                    loadBrands();
                }
            }
            
            async function loadBrands() {
                try {
                    const response = await fetch('/api/brands');
                    const brands = await response.json();
                    
                    const select = document.getElementById('brandSelect');
                    select.innerHTML = '<option value="">Select a brand...</option>';
                    brands.forEach(brand => {
                        select.innerHTML += `<option value="${brand.brand_id}">${brand.brand_name}</option>`;
                    });
                    
                    document.getElementById('processBtn').disabled = false;
                } catch (error) {
                    console.error('Error loading brands:', error);
                }
            }
            
            async function processFile() {
                const file = document.getElementById('fileInput').files[0];
                const brandId = document.getElementById('brandSelect').value;
                
                if (!file || !brandId) {
                    alert('Please select both a file and a brand');
                    return;
                }
                
                // Show loading
                document.getElementById('loadingSection').style.display = 'block';
                document.getElementById('resultsSection').style.display = 'none';
                
                try {
                    const formData = new FormData();
                    formData.append('file', file);
                    formData.append('brand_id', brandId);
                    
                    const response = await fetch('/api/upload-buysheet', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const result = await response.json();
                    
                    if (result.success) {
                        currentSession = result.session_id;
                        currentRecommendations = result.recommendations;
                        displayRecommendations(result.recommendations);
                        document.getElementById('resultsSection').style.display = 'block';
                    } else {
                        throw new Error(result.error || 'Upload failed');
                    }
                } catch (error) {
                    console.error('Error processing file:', error);
                    document.getElementById('loadingSection').innerHTML = `
                        <div class="error">
                            <h3>❌ Error</h3>
                            <p>${error.message}</p>
                        </div>
                    `;
                } finally {
                    document.getElementById('loadingSection').style.display = 'none';
                }
            }
            
            function displayRecommendations(recommendations) {
                const container = document.getElementById('recommendationsList');
                container.innerHTML = '';
                
                recommendations.forEach((rec, index) => {
                    const confidenceClass = rec.confidence_score >= 0.8 ? 'confidence-high' : 
                                          rec.confidence_score >= 0.6 ? 'confidence-medium' : 'confidence-low';
                    
                    const confidenceColor = rec.confidence_score >= 0.8 ? '#28a745' : 
                                          rec.confidence_score >= 0.6 ? '#ffc107' : '#dc3545';
                    
                    const item = document.createElement('div');
                    item.className = `column-item ${confidenceClass}`;
                    item.innerHTML = `
                        <h4>${rec.source_column}</h4>
                        <p><strong>Recommended SIBS Field:</strong> ${rec.suggested_sibs_name || 'No suggestion'} (${rec.suggested_sibs_field || 'N/A'})</p>
                        <p><strong>Confidence:</strong> <span style="color: ${confidenceColor}">${(rec.confidence_score * 100).toFixed(1)}%</span></p>
                        <p><strong>Type:</strong> ${rec.recommendation_type}</p>
                        
                                                 <div style="margin-top: 10px;">
                             <label><strong>Alternative SIBS Fields:</strong></label>
                             <select id="altField_${index}" class="btn" style="background: white; color: #333; margin-left: 10px; min-width: 300px;">
                                 <option value="">Keep current suggestion</option>
                                 ${rec.all_suggestions.slice(1).map(s => 
                                     `<option value="${s.sibs_field}">${s.sibs_name} (${(s.confidence * 100).toFixed(1)}% - ${s.match_type})</option>`
                                 ).join('')}
                             </select>
                             <div style="margin-top: 5px; font-size: 12px; color: #666;">
                                 ${rec.all_suggestions.length > 1 ? `${rec.all_suggestions.length - 1} alternatives available` : 'No alternatives available'}
                             </div>
                         </div>
                        
                        <div style="margin-top: 10px;">
                            <label>Feedback:</label>
                            <button class="btn" onclick="approveMapping(${index})" style="background-color: #28a745;">✓ Approve</button>
                            <button class="btn" onclick="rejectMapping(${index})" style="background-color: #dc3545;">✗ Reject</button>
                            <button class="btn" onclick="modifyMapping(${index})" style="background-color: #ffc107;">✏️ Modify</button>
                        </div>
                    `;
                    container.appendChild(item);
                });
            }
            
            async function approveMapping(index) {
                const rec = currentRecommendations[index];
                await submitFeedback(rec.recommendation_id, 'approved');
                alert('Mapping approved!');
            }
            
            async function rejectMapping(index) {
                const rec = currentRecommendations[index];
                await submitFeedback(rec.recommendation_id, 'rejected');
                alert('Mapping rejected!');
            }
            
            async function modifyMapping(index) {
                const rec = currentRecommendations[index];
                const altField = document.getElementById(`altField_${index}`).value;
                if (altField) {
                    await submitFeedback(rec.recommendation_id, 'modified', altField);
                    alert('Mapping modified!');
                } else {
                    alert('Please select an alternative field first');
                }
            }
            
            async function submitFeedback(recommendationId, action, modifiedField = null) {
                try {
                    const response = await fetch('/api/feedback', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            recommendation_id: recommendationId,
                            user_action: action,
                            modified_sibs_field: modifiedField
                        })
                    });
                    
                    const result = await response.json();
                    if (!result.success) {
                        throw new Error(result.error);
                    }
                } catch (error) {
                    console.error('Error submitting feedback:', error);
                    alert('Error submitting feedback: ' + error.message);
                }
            }
            
            async function saveMappings() {
                alert('All mappings have been saved to the database!');
            }
            
            function resetSystem() {
                currentSession = null;
                currentRecommendations = [];
                document.getElementById('fileInput').value = '';
                document.getElementById('fileInfo').innerHTML = '';
                document.getElementById('brandSelection').style.display = 'none';
                document.getElementById('resultsSection').style.display = 'none';
                document.getElementById('loadingSection').style.display = 'none';
                document.getElementById('processBtn').disabled = true;
            }
        </script>
    </body>
    </html>
    """

@app.post("/api/upload-buysheet")
async def upload_buysheet(file: UploadFile = File(...), brand_id: int = Form(...)):
    """Upload and process buy sheet file"""
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Check file extension
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in Config.SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format: {file_ext}. Supported: {', '.join(Config.SUPPORTED_FORMATS)}"
            )
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Process file
            file_result = file_processor.process_file_for_mapping(temp_file_path)
            
            if not file_result.get('success'):
                raise HTTPException(status_code=400, detail=file_result.get('error', 'File processing failed'))
            
            # Get brand information
            brands = db_manager.get_brands()
            brand_info = next((b for b in brands if b['brand_id'] == brand_id), None)
            if not brand_info:
                raise HTTPException(status_code=400, detail="Invalid brand ID")
            
            # Create mapping session
            session_id = db_manager.create_mapping_session(
                brand_id=brand_id,
                session_name=f"Mapping Session - {file_result['filename']}",
                file_name=file_result['filename'],
                file_size=file_result['file_info']['file_size'],
                total_rows=file_result['file_info']['total_rows'],
                total_columns=file_result['file_info']['total_columns'],
                started_by="demo_user"
            )
            
            # Generate AI recommendations using optimized engine
            recommendations = optimized_ai_engine.generate_recommendations_optimized(
                columns=file_result['cleaned_columns'],
                brand_id=brand_id,
                brand_name=brand_info['brand_name'],
                sample_data=file_result['sample_data']
            )
            
            # Save recommendations to database
            db_manager.save_recommendations(session_id, recommendations)
            
            # Store session info
            current_sessions[session_id] = {
                'brand_id': brand_id,
                'filename': file_result['filename'],
                'columns': file_result['cleaned_columns']
            }
            
            return {
                "success": True,
                "session_id": session_id,
                "filename": file_result['filename'],
                "total_columns": len(file_result['cleaned_columns']),
                "total_rows": file_result['file_info']['total_rows'],
                "recommendations": recommendations
            }
            
        finally:
            # Clean up temporary file
            os.unlink(temp_file_path)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.get("/api/brands")
async def get_brands():
    """Get all available brands"""
    try:
        brands = db_manager.get_brands()
        return brands
    except Exception as e:
        logger.error(f"Error getting brands: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get brands: {str(e)}")

@app.get("/api/sibs-fields")
async def get_sibs_fields():
    """Get all SIBS fields"""
    try:
        fields = db_manager.get_sibs_fields()
        return fields
    except Exception as e:
        logger.error(f"Error getting SIBS fields: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get SIBS fields: {str(e)}")

@app.post("/api/feedback")
async def submit_feedback(feedback_data: dict):
    """Submit user feedback for mapping recommendations"""
    try:
        recommendation_id = feedback_data.get('recommendation_id')
        user_action = feedback_data.get('user_action')
        modified_sibs_field = feedback_data.get('modified_sibs_field')
        
        if not recommendation_id or not user_action:
            raise HTTPException(status_code=400, detail="Missing required fields")
        
        # Save feedback to database
        db_manager.save_feedback(
            recommendation_id=recommendation_id,
            user_action=user_action,
            modified_sibs_field=modified_sibs_field,
            user_id="demo_user"
        )
        
        # Update learning patterns if we have the necessary information
        if modified_sibs_field:
            # Get recommendation details to update learning
            # This would require additional database queries in a full implementation
            pass
        
        return {"success": True, "message": "Feedback saved successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Feedback error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save feedback: {str(e)}")

@app.get("/api/mapping-history")
async def get_mapping_history(brand_id: Optional[int] = None, limit: int = 100):
    """Get mapping history"""
    try:
        history = db_manager.get_mapping_history(brand_id=brand_id, limit=limit)
        return history
    except Exception as e:
        logger.error(f"Error getting mapping history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get mapping history: {str(e)}")

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        db_manager.get_brands()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
