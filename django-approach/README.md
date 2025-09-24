# Django CloudFront Video Streaming App

A Django application that generates CloudFront signed cookies for secure HLS video streaming.

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure settings:**
   Edit `video_streaming/settings.py` and update the CloudFront configuration:
   ```python
   CLOUDFRONT_DOMAIN = "your-domain.cloudfront.net"  # Your CloudFront domain
   CLOUDFRONT_KEY_PAIR_ID = "KXXXXXXXXXXXX"          # Your key pair ID
   CF_PRIVATE_KEY_PARAM = "/video/cf/private_key"    # SSM parameter name
   CF_COOKIE_DOMAIN = ".yourdomain.com"              # Cookie domain
   CF_TTL_SECONDS = 3600                             # Cookie TTL (1 hour)
   CF_PREFIX = "vod"                                 # S3 prefix for videos
   ```

3. **Set environment variables:**
   ```bash
   export AWS_REGION=ap-south-1  # or your preferred region
   export CF_PRIVATE_KEY_PARAM=/video/cf/private_key
   ```

4. **Run migrations:**
   ```bash
   python manage.py migrate
   ```

5. **Start the server:**
   ```bash
   python manage.py runserver
   ```

## Usage

### Web Interface
- Visit `http://localhost:8000/` to access the test player
- Enter a video ID and click "Load Video"
- The app will authenticate and start video playback

### API Endpoint
- **POST** `/auth/test/{video_id}/` - Returns signed cookies and play URL

Example:
```bash
curl -X POST http://localhost:8000/auth/test/12345/ -c cookies.txt
```

## Files Structure

```
streaming/
├── utils/
│   └── cf_cookies.py      # CloudFront signed cookie generation
├── templates/
│   └── streaming/
│       └── test_player.html  # HLS video player
├── views.py               # Django views
└── urls.py               # URL routing
```

## Notes

- The `@csrf_exempt` decorator is used for testing only - remove in production
- Make sure your SSM parameter contains the full PEM private key
- Your S3 bucket should be private with CloudFront OAC access only
- The video player uses HLS.js for cross-browser compatibility

## Testing Flow

1. Django generates signed CloudFront cookies
2. Cookies are set in the browser automatically
3. Video player requests HLS manifest from CloudFront
4. CloudFront validates cookies and serves content
5. Video plays in the browser