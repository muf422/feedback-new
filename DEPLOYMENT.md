# Deployment Guide for Quran Recitation Feedback v2

## 🚀 Quick Deployment Options

### 1. Streamlit Cloud (Recommended - Free)

**Steps:**
1. Go to [Streamlit Cloud](https://streamlit.io/cloud)
2. Sign in with your GitHub account
3. Click "New app"
4. Select repository: `Em-Deesha/Quran-Recitation-feedback-generator`
5. Branch: `main`
6. Main file path: `app.py`
7. Click "Deploy!"

**Benefits:**
- ✅ Free hosting
- ✅ Automatic deployments from GitHub
- ✅ Built-in SSL
- ✅ Custom domains supported

### 2. Heroku Deployment

**Prerequisites:**
- Heroku CLI installed
- Heroku account

**Steps:**
```bash
# Install Heroku CLI first
# Then run these commands:

heroku create your-app-name
git push heroku main
heroku open
```

**Note:** Heroku requires a `Procfile` (already included) and may need additional configuration for large models.

### 3. Docker Deployment

**Local Docker:**
```bash
# Build image
docker build -t quran-feedback .

# Run container
docker run -p 8501:8501 quran-feedback
```

**Docker Hub:**
```bash
# Tag and push to Docker Hub
docker tag quran-feedback your-username/quran-feedback
docker push your-username/quran-feedback
```

### 4. Railway Deployment

**Steps:**
1. Go to [Railway](https://railway.app)
2. Connect GitHub account
3. Select repository
4. Deploy automatically

### 5. Render Deployment

**Steps:**
1. Go to [Render](https://render.com)
2. Connect GitHub
3. Create new Web Service
4. Select repository
5. Build command: `pip install -r requirements.txt`
6. Start command: `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0`

## 🔧 Configuration for Production

### Environment Variables
Create a `.env` file for production:
```env
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=0.0.0.0
```

### Performance Optimization
- **GPU Support**: For faster transcription, use GPU-enabled instances
- **Model Caching**: The model is cached after first download
- **Memory**: Ensure at least 2GB RAM for the model

### Security Considerations
- Use HTTPS in production
- Consider rate limiting for API usage
- Monitor resource usage

## 📊 Monitoring & Maintenance

### Health Checks
- Streamlit provides built-in health checks at `/_stcore/health`
- Monitor application logs for errors

### Updates
- Push changes to GitHub
- Most platforms auto-deploy from main branch
- Monitor deployment logs for issues

## 🆘 Troubleshooting

### Common Issues:
1. **Model Download Timeout**: Increase timeout settings
2. **Memory Issues**: Use larger instance types
3. **Audio Format Errors**: Check file upload limits

### Support:
- Check application logs
- Verify all dependencies are installed
- Test locally before deploying

## 📈 Scaling Considerations

### For High Traffic:
- Use load balancers
- Consider model serving optimization
- Implement caching strategies
- Monitor resource usage

### Cost Optimization:
- Use spot instances for development
- Implement auto-scaling
- Monitor usage patterns
