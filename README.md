# Private Chatbot with RAG

A fully offline private chatbot with Retrieval-Augmented Generation (RAG) capabilities using local vector database and LLM.

## Features

- 🤖 **Local LLM Integration** - Uses Ollama for completely offline AI inference
- 📚 **RAG Support** - ChromaDB vector database for document-based conversations
- 🔒 **Privacy-First** - Everything runs locally, no data leaves your machine
- 📄 **Document Processing** - Supports PDF, DOCX, and TXT files
- 🎨 **Modern UI** - Clean React TypeScript interface
- ⚡ **Fast Setup** - Easy installation and configuration

## Architecture

```
├── backend/          # Python FastAPI server
│   ├── services/     # Core services (LLM, Vector Store, Document Processing)
│   ├── main.py       # API endpoints
│   └── requirements.txt
├── frontend/         # React TypeScript UI
│   ├── src/          # React components and styles
│   └── package.json
└── docs/            # Documentation
```

## Prerequisites

1. **Python 3.8+**
2. **Node.js 16+**
3. **Ollama** - Download from [ollama.ai](https://ollama.ai)

## Quick Start

### 1. Install Ollama and Pull a Model

```bash
# Install Ollama (follow instructions at ollama.ai)
# Then pull a model (e.g., Llama 2)
ollama pull llama2
```

### 2. Set Up Backend

```bash
cd backend
pip install -r requirements.txt
python main.py
```

The backend will start on `http://localhost:8000`

### 3. Set Up Frontend

```bash
cd frontend
npm install
npm start
```

The frontend will start on `http://localhost:3000`

## Usage

1. **Start Ollama**: Ensure Ollama is running with your chosen model
2. **Upload Documents**: Use the sidebar to upload PDF, DOCX, or TXT files
3. **Chat**: Ask questions about your documents or have general conversations
4. **Toggle RAG**: Enable/disable document search in the sidebar

## Configuration

### Backend Configuration

Edit `backend/services/llm_service.py` to change:
- Model name (default: `llama2`)
- Ollama URL (default: `http://localhost:11434`)

### Frontend Configuration

Edit `frontend/src/App.tsx` to customize:
- API endpoints
- UI behavior
- File upload restrictions

## API Endpoints

- `POST /chat` - Send messages to the chatbot
- `POST /upload-document` - Upload documents for RAG
- `GET /documents` - List uploaded documents
- `DELETE /documents/{filename}` - Delete a document
- `GET /health` - Health check

## Supported Document Types

- **PDF** (.pdf)
- **Word Documents** (.docx, .doc)
- **Text Files** (.txt)

## Troubleshooting

### Common Issues

1. **"Ollama not available"**
   - Ensure Ollama is installed and running
   - Check if the model is pulled: `ollama list`

2. **Backend won't start**
   - Install dependencies: `pip install -r requirements.txt`
   - Check Python version: `python --version`

3. **Frontend build errors**
   - Install dependencies: `npm install`
   - Check Node.js version: `node --version`

4. **Document upload fails**
   - Check file format (PDF, DOCX, TXT only)
   - Ensure backend is running
   - Check file size limits

### Performance Tips

- Use smaller models (e.g., `llama2:7b`) for faster responses
- Limit document chunk size for better performance
- Consider using GPU acceleration with Ollama

## Development

### Adding New Document Types

1. Update `document_processor.py` with new extraction logic
2. Add file type validation in the frontend
3. Update the supported formats list

### Customizing the LLM

1. Pull different models: `ollama pull <model-name>`
2. Update `llm_service.py` with the new model name
3. Adjust prompt templates as needed

## Security Notes

- All data stays on your local machine
- No external API calls (except for initial model downloads)
- Documents are stored locally in the `uploads/` directory
- Vector embeddings are stored in `chroma_db/` directory

## License

MIT License - feel free to modify and distribute as needed.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review Ollama documentation
3. Check component logs for error details
