import React, { useState, useEffect } from 'react';
import { Upload, Mail, Search, Plus, Edit2, Trash2, Save, X, FileText, Image, File } from 'lucide-react';

// Mock backend API (replace with actual Flask API endpoints)
const API_BASE = 'http://localhost:5000/api';

const CloudNotes = () => {
  const [notes, setNotes] = useState([]);
  const [currentNote, setCurrentNote] = useState(null);
  const [isEditing, setIsEditing] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [userEmail, setUserEmail] = useState('user@example.com');
  const [notification, setNotification] = useState('');

  // Load sample notes on mount
  useEffect(() => {
    const sampleNotes = [
      {
        id: '1',
        title: 'Welcome to CloudNotes',
        content: 'Your notes are automatically saved to AWS DynamoDB!',
        tags: ['welcome', 'tutorial'],
        createdAt: new Date().toISOString(),
        attachments: []
      }
    ];
    setNotes(sampleNotes);
  }, []);

  const showNotification = (message) => {
    setNotification(message);
    setTimeout(() => setNotification(''), 3000);
  };

  const createNote = () => {
    const newNote = {
      id: Date.now().toString(),
      title: 'New Note',
      content: '',
      tags: [],
      createdAt: new Date().toISOString(),
      attachments: []
    };
    setCurrentNote(newNote);
    setIsEditing(true);
  };

  const saveNote = async () => {
    if (!currentNote) return;

    try {
      // In production: await fetch(`${API_BASE}/notes`, { method: 'POST', body: JSON.stringify(currentNote) })
      
      const existingIndex = notes.findIndex(n => n.id === currentNote.id);
      if (existingIndex >= 0) {
        const updated = [...notes];
        updated[existingIndex] = currentNote;
        setNotes(updated);
        showNotification('✓ Note updated and saved to DynamoDB');
      } else {
        setNotes([currentNote, ...notes]);
        showNotification('✓ Note created and saved to DynamoDB');
      }
      
      // Simulate email confirmation
      setTimeout(() => {
        showNotification(`📧 Confirmation email sent to ${userEmail}`);
      }, 1000);
      
      setIsEditing(false);
    } catch (error) {
      showNotification('❌ Error saving note');
    }
  };

  const deleteNote = async (noteId) => {
    if (!window.confirm('Delete this note?')) return;
    
    try {
      // In production: await fetch(`${API_BASE}/notes/${noteId}`, { method: 'DELETE' })
      setNotes(notes.filter(n => n.id !== noteId));
      if (currentNote?.id === noteId) {
        setCurrentNote(null);
        setIsEditing(false);
      }
      showNotification('✓ Note deleted from DynamoDB');
    } catch (error) {
      showNotification('❌ Error deleting note');
    }
  };

  const handleFileUpload = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    // Simulate S3 upload
    const attachment = {
      id: Date.now().toString(),
      name: file.name,
      size: file.size,
      type: file.type,
      url: URL.createObjectURL(file) // In production: S3 URL
    };

    setCurrentNote({
      ...currentNote,
      attachments: [...(currentNote.attachments || []), attachment]
    });
    
    showNotification(`📎 ${file.name} uploaded to S3`);
  };

  const filteredNotes = notes.filter(note =>
    note.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    note.content.toLowerCase().includes(searchQuery.toLowerCase()) ||
    note.tags.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <div className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="bg-indigo-600 p-2 rounded-lg">
                <FileText className="w-6 h-6 text-white" />
              </div>
              <h1 className="text-2xl font-bold text-gray-900">CloudNotes</h1>
              <span className="text-sm text-gray-500">AWS-Powered Note Taking</span>
            </div>
            
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2 text-sm text-gray-600">
                <Mail className="w-4 h-4" />
                <span>{userEmail}</span>
              </div>
              <button
                onClick={createNote}
                className="bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 flex items-center space-x-2"
              >
                <Plus className="w-4 h-4" />
                <span>New Note</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Notification */}
      {notification && (
        <div className="fixed top-20 right-4 bg-green-500 text-white px-6 py-3 rounded-lg shadow-lg z-50 animate-fade-in">
          {notification}
        </div>
      )}

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="grid grid-cols-12 gap-6">
          {/* Notes List */}
          <div className="col-span-4 bg-white rounded-lg shadow-sm p-4">
            <div className="mb-4">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 w-5 h-5 text-gray-400" />
                <input
                  type="text"
                  placeholder="Search notes, tags..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>
            </div>

            <div className="space-y-2 overflow-y-auto" style={{ maxHeight: 'calc(100vh - 250px)' }}>
              {filteredNotes.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <FileText className="w-12 h-12 mx-auto mb-2 opacity-50" />
                  <p>No notes found</p>
                </div>
              ) : (
                filteredNotes.map(note => (
                  <div
                    key={note.id}
                    onClick={() => {
                      setCurrentNote(note);
                      setIsEditing(false);
                    }}
                    className={`p-3 rounded-lg cursor-pointer transition-colors ${
                      currentNote?.id === note.id
                        ? 'bg-indigo-50 border-2 border-indigo-300'
                        : 'bg-gray-50 hover:bg-gray-100 border-2 border-transparent'
                    }`}
                  >
                    <h3 className="font-semibold text-gray-900 truncate">{note.title}</h3>
                    <p className="text-sm text-gray-600 truncate">{note.content}</p>
                    <div className="flex items-center justify-between mt-2">
                      <div className="flex flex-wrap gap-1">
                        {note.tags.map(tag => (
                          <span key={tag} className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded">
                            {tag}
                          </span>
                        ))}
                      </div>
                      <span className="text-xs text-gray-400">
                        {new Date(note.createdAt).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Note Editor */}
          <div className="col-span-8 bg-white rounded-lg shadow-sm p-6">
            {!currentNote ? (
              <div className="flex flex-col items-center justify-center h-full text-gray-500">
                <FileText className="w-16 h-16 mb-4 opacity-50" />
                <p className="text-lg">Select a note or create a new one</p>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Toolbar */}
                <div className="flex items-center justify-between pb-4 border-b border-gray-200">
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => setIsEditing(!isEditing)}
                      className={`p-2 rounded-lg ${isEditing ? 'bg-indigo-100 text-indigo-600' : 'text-gray-600 hover:bg-gray-100'}`}
                    >
                      <Edit2 className="w-5 h-5" />
                    </button>
                    
                    <label className="p-2 rounded-lg text-gray-600 hover:bg-gray-100 cursor-pointer">
                      <Upload className="w-5 h-5" />
                      <input
                        type="file"
                        onChange={handleFileUpload}
                        className="hidden"
                        accept="image/*,.pdf,.doc,.docx"
                      />
                    </label>
                    
                    <button
                      onClick={() => deleteNote(currentNote.id)}
                      className="p-2 rounded-lg text-red-600 hover:bg-red-50"
                    >
                      <Trash2 className="w-5 h-5" />
                    </button>
                  </div>

                  <div className="flex items-center space-x-2">
                    {isEditing && (
                      <>
                        <button
                          onClick={() => {
                            setIsEditing(false);
                            setCurrentNote(notes.find(n => n.id === currentNote.id) || null);
                          }}
                          className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg"
                        >
                          <X className="w-5 h-5" />
                        </button>
                        <button
                          onClick={saveNote}
                          className="bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 flex items-center space-x-2"
                        >
                          <Save className="w-4 h-4" />
                          <span>Save</span>
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {/* Note Content */}
                <div className="space-y-4">
                  {isEditing ? (
                    <input
                      type="text"
                      value={currentNote.title}
                      onChange={(e) => setCurrentNote({ ...currentNote, title: e.target.value })}
                      className="w-full text-2xl font-bold border-none focus:outline-none focus:ring-0"
                      placeholder="Note title..."
                    />
                  ) : (
                    <h2 className="text-2xl font-bold text-gray-900">{currentNote.title}</h2>
                  )}

                  {isEditing ? (
                    <textarea
                      value={currentNote.content}
                      onChange={(e) => setCurrentNote({ ...currentNote, content: e.target.value })}
                      className="w-full min-h-64 border border-gray-300 rounded-lg p-4 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                      placeholder="Start typing your note..."
                    />
                  ) : (
                    <div className="prose max-w-none">
                      <p className="text-gray-700 whitespace-pre-wrap">{currentNote.content}</p>
                    </div>
                  )}

                  {/* Attachments */}
                  {currentNote.attachments && currentNote.attachments.length > 0 && (
                    <div className="border-t border-gray-200 pt-4">
                      <h3 className="text-sm font-semibold text-gray-700 mb-2">Attachments (S3)</h3>
                      <div className="grid grid-cols-2 gap-2">
                        {currentNote.attachments.map(att => (
                          <div key={att.id} className="flex items-center space-x-2 p-2 bg-gray-50 rounded-lg">
                            {att.type.startsWith('image/') ? (
                              <Image className="w-5 h-5 text-blue-600" />
                            ) : (
                              <File className="w-5 h-5 text-gray-600" />
                            )}
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium text-gray-900 truncate">{att.name}</p>
                              <p className="text-xs text-gray-500">{(att.size / 1024).toFixed(1)} KB</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* AWS Services Info */}
                <div className="border-t border-gray-200 pt-4 mt-6">
                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div className="p-3 bg-blue-50 rounded-lg">
                      <p className="text-xs text-blue-600 font-semibold">DynamoDB</p>
                      <p className="text-xs text-gray-600 mt-1">Notes Storage</p>
                    </div>
                    <div className="p-3 bg-green-50 rounded-lg">
                      <p className="text-xs text-green-600 font-semibold">S3</p>
                      <p className="text-xs text-gray-600 mt-1">File Storage</p>
                    </div>
                    <div className="p-3 bg-purple-50 rounded-lg">
                      <p className="text-xs text-purple-600 font-semibold">SES</p>
                      <p className="text-xs text-gray-600 mt-1">Email Service</p>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default CloudNotes;