// Express.js backend for generating CloudFront signed cookies
const express = require("express");
const cors = require("cors");
const crypto = require("crypto");
const fs = require("fs");
require("dotenv").config();

const app = express();

// CORS configuration
app.use(
  cors({
    origin: true, // Allow all origins for development
    credentials: true, // Important for cookies
  })
);

app.use(express.json());

// CloudFront Signer Class
class CloudFrontSigner {
  constructor(keyPairId, privateKeyPath) {
    this.keyPairId = keyPairId;
    this.privateKey = fs.readFileSync(privateKeyPath, "utf8");
  }

  generateSignedCookies(resourcePath, expirationTime, ipAddress = null) {
    const policy = {
      Statement: [
        {
          Resource: resourcePath,
          Condition: {
            DateLessThan: {
              "AWS:EpochTime": expirationTime,
            },
          },
        },
      ],
    };

    // Optionally add IP restriction
    if (ipAddress) {
      policy.Statement[0].Condition["IpAddress"] = {
        "AWS:SourceIp": ipAddress,
      };
    }

    const policyString = JSON.stringify(policy);
    const base64Policy = Buffer.from(policyString)
      .toString("base64")
      .replace(/\+/g, "-")
      .replace(/\//g, "_")
      .replace(/=/g, "~");

    const signature = this.sign(policyString);

    return {
      "CloudFront-Policy": base64Policy,
      "CloudFront-Signature": signature,
      "CloudFront-Key-Pair-Id": this.keyPairId,
    };
  }

  generateSignedUrl(url, expirationTime) {
    const expires = Math.floor(expirationTime);
    const stringToSign = `GET\n\n\n${expires}\n${url.replace("https://", "/")}`;

    const signature = this.sign(stringToSign);
    const signedUrl = `${url}?Expires=${expires}&Signature=${signature}&Key-Pair-Id=${this.keyPairId}`;

    return signedUrl;
  }

  sign(message) {
    const sign = crypto.createSign("RSA-SHA1");
    sign.update(message);
    const signature = sign.sign(this.privateKey, "base64");

    return signature.replace(/\+/g, "-").replace(/\//g, "_").replace(/=/g, "~");
  }
}

// Initialize signer
const signer = new CloudFrontSigner(
  process.env.CLOUDFRONT_KEY_PAIR_ID,
  process.env.PRIVATE_KEY_PATH || "./private_key.pem"
);

// Middleware to check authentication (implement your auth logic)
const authenticate = (req, res, next) => {
  // Implement your authentication logic here
  // For example, check JWT token, session, etc.

  // For demo purposes, we'll just check for a header
  const authToken = req.headers["authorization"];

  if (!authToken) {
    return res.status(401).json({ error: "Unauthorized" });
  }

  // Validate token (implement your logic)
  // ...

  next();
};

// Route to get signed cookies for HLS video access
app.get("/api/get-video-access", (req, res) => {
  try {
    // Get client IP for additional security (optional)
    const clientIp = req.headers["x-forwarded-for"] || req.socket.remoteAddress;

    // Set expiration time (e.g., 4 hours from now)
    const expirationTime = Math.floor(Date.now() / 1000) + 60 * 60 * 4;

    // Generate signed cookies for the video path
    // Using wildcard to cover all segments and playlists
    const resourcePath = `https://${process.env.CLOUDFRONT_DOMAIN}/*`;

    const cookies = signer.generateSignedCookies(
      resourcePath,
      expirationTime,
      null // or clientIp for IP restriction
    );

    // Set cookies with secure options
    const cookieOptions = {
      domain: process.env.COOKIE_DOMAIN || ".aimonk.live",
      path: "/",
      secure: false, // Set to false for local development
      httpOnly: false, // Allow JavaScript access for debugging
      sameSite: "lax", // For local development
      maxAge: 4 * 60 * 60 * 1000, // 4 hours in milliseconds
    };

    // Set all three required cookies
    Object.entries(cookies).forEach(([name, value]) => {
      res.cookie(name, value, cookieOptions);
    });

    // Also return the video URL for the frontend
    res.json({
      success: true,
      videoUrl: `https://${process.env.CLOUDFRONT_DOMAIN}/annotated_track_test-final/9th_sept_IMG_3551_processed.m3u8`,
      expiresAt: new Date(expirationTime * 1000).toISOString(),
    });
  } catch (error) {
    console.error("Error generating signed cookies:", error);
    res.status(500).json({ error: "Failed to generate video access" });
  }
});

// Route to get signed URL (alternative approach)
app.get("/api/get-signed-url", authenticate, (req, res) => {
  try {
    const { videoPath } = req.query;

    if (!videoPath) {
      return res.status(400).json({ error: "Video path required" });
    }

    // Set expiration time
    const expirationTime = Math.floor(Date.now() / 1000) + 60 * 60 * 4;

    // Generate signed URL
    const url = `https://${process.env.CLOUDFRONT_DOMAIN}${videoPath}`;
    const signedUrl = signer.generateSignedUrl(url, expirationTime);

    res.json({
      success: true,
      signedUrl,
      expiresAt: new Date(expirationTime * 1000).toISOString(),
    });
  } catch (error) {
    console.error("Error generating signed URL:", error);
    res.status(500).json({ error: "Failed to generate signed URL" });
  }
});

// Health check
app.get("/health", (req, res) => {
  res.json({ status: "ok" });
});

const PORT = process.env.PORT || 3001;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});

// Environment variables (.env file)
/*
CLOUDFRONT_DOMAIN=your-distribution.cloudfront.net
CLOUDFRONT_KEY_PAIR_ID=YOUR_KEY_PAIR_ID
PRIVATE_KEY_PATH=./private_key.pem
COOKIE_DOMAIN=.yourdomain.com
FRONTEND_URL=https://yourdomain.com
PORT=3001
*/
