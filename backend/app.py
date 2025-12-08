from flask import Flask, request, jsonify
from flask_cors import CORS
import boto3
from botocore.exceptions import ClientError
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# AWS Configuration
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
DYNAMODB_TABLE = os.getenv('DYNAMODB_TABLE', 'cloudnotes-notes')
S3_BUCKET = os.getenv('S3_BUCKET', 'cloudnotes-attachments')

print(f"🔧 Configuration:")
print(f"   Region: {AWS_REGION}")
print(f"   DynamoDB Table: {DYNAMODB_TABLE}")
print(f"   S3 Bucket: {S3_BUCKET}")

# Initialize AWS clients
try:
    dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
    s3_client = boto3.client('s3', region_name=AWS_REGION)
    table = dynamodb.Table(DYNAMODB_TABLE)
    print("✅ AWS clients initialized successfully")
except Exception as e:
    print(f"❌ Error initializing AWS clients: {e}")

# Check if SES is available (AWS Academy might restrict this)
SES_AVAILABLE = False
try:
    ses_client = boto3.client('ses', region_name=AWS_REGION)
    ses_client.list_verified_email_addresses()
    SES_AVAILABLE = True
    print("✅ SES is available")
except Exception as e:
    print(f"⚠️  SES not available (using mock): {e}")

# ==================== Helper Functions ====================

def send_email(recipient, subject, body):
    """Send email via SES or mock for AWS Academy"""
    if SES_AVAILABLE:
        try:
            response = ses_client.send_email(
                Source=recipient,  # Must be verified in SES
                Destination={'ToAddresses': [recipient]},
                Message={
                    'Subject': {'Data': subject},
                    'Body': {'Text': {'Data': body}}
                }
            )
            print(f"📧 Email sent to {recipient}")
            return True
        except ClientError as e:
            print(f"❌ Email error: {e}")
            return False
    else:
        # Mock email for AWS Academy
        print("=" * 70)
        print(f"📧 MOCK EMAIL NOTIFICATION")
        print(f"   To: {recipient}")
        print(f"   Subject: {subject}")
        print(f"   Body: {body}")
        print("=" * 70)
        
        # Log to file for demo purposes
        try:
            with open("email_log.txt", "a") as f:
                f.write(f"\n[{datetime.now()}]\n")
                f.write(f"To: {recipient}\n")
                f.write(f"Subject: {subject}\n")
                f.write(f"Body: {body}\n")
                f.write("-" * 70 + "\n")
        except Exception as e:
            print(f"Warning: Could not write to email log: {e}")
        
        return True

def upload_to_s3(file_obj, filename, user_email):
    """Upload file to S3 bucket"""
    try:
        # Create unique key with user email prefix
        key = f"{user_email}/{uuid.uuid4()}_{filename}"
        
        # Upload file to S3
        s3_client.upload_fileobj(
            file_obj,
            S3_BUCKET,
            key,
            ExtraArgs={'ContentType': file_obj.content_type}
        )
        
        # Generate presigned URL (valid for 1 hour)
        url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': S3_BUCKET, 'Key': key},
            ExpiresIn=3600
        )
        
        print(f"📁 File uploaded: {filename} → s3://{S3_BUCKET}/{key}")
        return {'url': url, 'key': key}
        
    except ClientError as e:
        print(f"❌ S3 upload error: {e}")
        return None

# ==================== API Routes ====================

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'services': {
            'dynamodb': True,
            's3': True,
            'ses': SES_AVAILABLE
        }
    })

@app.route('/api/notes', methods=['POST'])
def create_note():
    """Create a new note"""
    try:
        data = request.json
        
        # Validate required fields
        if not data.get('title') or not data.get('user_email'):
            return jsonify({
                'success': False,
                'error': 'Title and user_email are required'
            }), 400
        
        # Create note object
        note_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        
        note = {
            'id': note_id,
            'user_email': data.get('user_email'),
            'title': data.get('title'),
            'content': data.get('content', ''),
            'tags': data.get('tags', []),
            'created_at': timestamp,
            'updated_at': timestamp,
            'attachments': data.get('attachments', [])
        }
        
        # Save to DynamoDB
        table.put_item(Item=note)
        print(f"✅ Note created: {note_id}")
        
        # Send confirmation email
        send_email(
            note['user_email'],
            'CloudNotes: Note Created',
            f"Your note '{note['title']}' has been saved successfully!\n\nCreated at: {timestamp}\n\n- CloudNotes Team"
        )
        
        return jsonify({
            'success': True,
            'note': note,
            'message': 'Note created successfully'
        }), 201
        
    except Exception as e:
        print(f"❌ Error creating note: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/notes', methods=['GET'])
def list_notes():
    """List all notes for a user"""
    try:
        user_email = request.args.get('user_email')
        
        if not user_email:
            return jsonify({
                'success': False,
                'error': 'user_email parameter is required'
            }), 400
        
        # Scan table with filter (in production, use GSI query)
        response = table.scan(
            FilterExpression='user_email = :email',
            ExpressionAttributeValues={':email': user_email}
        )
        
        notes = response.get('Items', [])
        
        # Sort by created_at descending
        notes.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        print(f"📋 Retrieved {len(notes)} notes for {user_email}")
        
        return jsonify({
            'success': True,
            'notes': notes,
            'count': len(notes)
        })
        
    except Exception as e:
        print(f"❌ Error listing notes: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/notes/<note_id>', methods=['GET'])
def get_note(note_id):
    """Get a specific note by ID"""
    try:
        response = table.get_item(Key={'id': note_id})
        
        if 'Item' not in response:
            return jsonify({
                'success': False,
                'error': 'Note not found'
            }), 404
        
        print(f"📄 Retrieved note: {note_id}")
        
        return jsonify({
            'success': True,
            'note': response['Item']
        })
        
    except Exception as e:
        print(f"❌ Error getting note: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/notes/<note_id>', methods=['PUT'])
def update_note(note_id):
    """Update an existing note"""
    try:
        data = request.json
        
        # Check if note exists
        response = table.get_item(Key={'id': note_id})
        if 'Item' not in response:
            return jsonify({
                'success': False,
                'error': 'Note not found'
            }), 404
        
        # Build update expression
        update_parts = []
        attr_values = {}
        attr_names = {}
        
        if 'title' in data:
            update_parts.append('#t = :title')
            attr_values[':title'] = data['title']
            attr_names['#t'] = 'title'
        
        if 'content' in data:
            update_parts.append('#c = :content')
            attr_values[':content'] = data['content']
            attr_names['#c'] = 'content'
        
        if 'tags' in data:
            update_parts.append('tags = :tags')
            attr_values[':tags'] = data['tags']
        
        if 'attachments' in data:
            update_parts.append('attachments = :attachments')
            attr_values[':attachments'] = data['attachments']
        
        # Always update timestamp
        update_parts.append('updated_at = :updated')
        attr_values[':updated'] = datetime.now().isoformat()
        
        update_expression = "SET " + ", ".join(update_parts)
        
        # Update in DynamoDB
        response = table.update_item(
            Key={'id': note_id},
            UpdateExpression=update_expression,
            ExpressionAttributeValues=attr_values,
            ExpressionAttributeNames=attr_names if attr_names else None,
            ReturnValues='ALL_NEW'
        )
        
        updated_note = response['Attributes']
        print(f"✅ Note updated: {note_id}")
        
        # Send confirmation email
        send_email(
            updated_note['user_email'],
            'CloudNotes: Note Updated',
            f"Your note '{updated_note['title']}' has been updated successfully!\n\n- CloudNotes Team"
        )
        
        return jsonify({
            'success': True,
            'note': updated_note,
            'message': 'Note updated successfully'
        })
        
    except Exception as e:
        print(f"❌ Error updating note: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/notes/<note_id>', methods=['DELETE'])
def delete_note(note_id):
    """Delete a note"""
    try:
        # Get note first to retrieve user email
        response = table.get_item(Key={'id': note_id})
        
        if 'Item' not in response:
            return jsonify({
                'success': False,
                'error': 'Note not found'
            }), 404
        
        note = response['Item']
        
        # Delete from DynamoDB
        table.delete_item(Key={'id': note_id})
        print(f"🗑️  Note deleted: {note_id}")
        
        # Send confirmation email
        send_email(
            note['user_email'],
            'CloudNotes: Note Deleted',
            f"Your note '{note['title']}' has been deleted.\n\n- CloudNotes Team"
        )
        
        return jsonify({
            'success': True,
            'message': 'Note deleted successfully'
        })
        
    except Exception as e:
        print(f"❌ Error deleting note: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload file to S3"""
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file provided'
            }), 400
        
        file = request.files['file']
        user_email = request.form.get('user_email', 'user@example.com')
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'Empty filename'
            }), 400
        
        # Upload to S3
        result = upload_to_s3(file, file.filename, user_email)
        
        if result:
            return jsonify({
                'success': True,
                'url': result['url'],
                'key': result['key'],
                'filename': file.filename,
                'message': 'File uploaded successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Upload failed'
            }), 500
        
    except Exception as e:
        print(f"❌ Error uploading file: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/notes/search', methods=['GET'])
def search_notes():
    """Search notes by title, content, or tags"""
    try:
        query = request.args.get('q', '').lower()
        user_email = request.args.get('user_email')
        
        if not query:
            return jsonify({
                'success': False,
                'error': 'Search query required'
            }), 400
        
        if not user_email:
            return jsonify({
                'success': False,
                'error': 'user_email parameter required'
            }), 400
        
        # Get all user's notes
        response = table.scan(
            FilterExpression='user_email = :email',
            ExpressionAttributeValues={':email': user_email}
        )
        
        notes = response.get('Items', [])
        
        # Filter by search query
        results = []
        for note in notes:
            title_match = query in note.get('title', '').lower()
            content_match = query in note.get('content', '').lower()
            tags_match = any(query in tag.lower() for tag in note.get('tags', []))
            
            if title_match or content_match or tags_match:
                results.append(note)
        
        # Sort by relevance (title matches first)
        results.sort(key=lambda x: query in x.get('title', '').lower(), reverse=True)
        
        print(f"🔍 Search '{query}': {len(results)} results")
        
        return jsonify({
            'success': True,
            'notes': results,
            'count': len(results),
            'query': query
        })
        
    except Exception as e:
        print(f"❌ Error searching notes: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ==================== Error Handlers ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500

# ==================== Main ====================

if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("🚀 CloudNotes API Server")
    print("=" * 70)
    print(f"📍 Environment: {os.getenv('FLASK_ENV', 'development')}")
    print(f"🌎 Region: {AWS_REGION}")
    print(f"💾 DynamoDB: {DYNAMODB_TABLE}")
    print(f"📦 S3 Bucket: {S3_BUCKET}")
    print(f"📧 SES Available: {SES_AVAILABLE}")
    print("=" * 70)
    print("\n✅ Server starting on http://localhost:5000")
    print("📚 API Documentation: /api/health")
    print("\nPress CTRL+C to stop\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)