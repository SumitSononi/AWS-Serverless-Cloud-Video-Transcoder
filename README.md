
# 🎬 AWS Serverless Cloud Video Transcoder

An event-driven serverless video transcoding pipeline built on AWS. The web interface requests a secure **Amazon S3 Presigned URL** via **API Gateway** and **AWS Lambda (`presign1818`)**, uploads raw videos directly to S3, and automatically triggers a second **AWS Lambda (`sksumit`)** to transcode the video into standardized web formats using **AWS Elemental MediaConvert**.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    User(["👤 User Browser<br/>(Cloud Video Transcoder UI)"])
    APIGW["🌐 Amazon API Gateway<br/>(REST/HTTP API + CORS)"]
    L1["⚡ AWS Lambda<br/>(presign1818)"]
    S3In[("🪣 Amazon S3<br/>(Input Bucket)")]
    L2["⚡ AWS Lambda<br/>(sksumit)"]
    MC["🎬 AWS Elemental<br/>MediaConvert"]
    S3Out[("🪣 Amazon S3<br/>(Output Bucket)")]
    IAM["🔐 AWS IAM<br/>(Least-Privilege Roles)"]

    User -- "1. Request upload URL" --> APIGW
    APIGW -- "2. Invoke" --> L1
    L1 -- "3. Return Presigned URL" --> User
    User -- "4. Direct PUT video upload" --> S3In
    S3In -- "5. s3:ObjectCreated trigger" --> L2
    L2 -- "6. Create transcoding job" --> MC
    MC -- "7. Read source video" --> S3In
    MC -- "8. Write transcoded formats" --> S3Out
    User -- "9. Download transcoded video" --> S3Out
    IAM -. "Permissions" .- L1
    IAM -. "Permissions" .- L2
    IAM -. "Permissions" .- MC
```

### 🔄 End-to-End Workflow
1. **Presigned URL Generation (`presign1818`):** The frontend calls **Amazon API Gateway**, which invokes the `presign1818` Lambda function to generate a temporary, secure S3 upload URL.
2. **Direct Browser-to-S3 Upload:** The user uploads video files (`MP4`, `AVI`, `MOV`, `MKV`, `WebM`) straight to the input **Amazon S3** bucket with real-time progress tracking.
3. **Event-Driven Job Trigger (`sksumit`):** Uploading a video fires an `s3:ObjectCreated` event notification that invokes the `sksumit` Lambda function.
4. **Serverless Video Transcoding:** `sksumit` submits a job to **AWS Elemental MediaConvert**, converting the source video into standardized multi-resolution web formats and storing the output in the destination S3 bucket.

---

## 🛠️ AWS Services & Components

| Component | Resource / Name | Role in Pipeline |
| :--- | :--- | :--- |
| **Amazon S3** | Source & Output Buckets | Stores raw uploads, supports direct presigned PUTs, and triggers Lambda on upload |
| **Amazon API Gateway** | Presign REST/HTTP API | Exposes `presign1818` to the browser with CORS enabled |
| **AWS Lambda (1)** | `presign1818` | Generates time-limited S3 presigned URLs for secure client uploads |
| **AWS Lambda (2)** | `sksumit` | Triggered by S3 events to configure and start MediaConvert jobs |
| **AWS Elemental MediaConvert** | On-Demand Queue | Converts raw video files into standardized web resolutions/formats |
| **AWS IAM** | Execution & Service Roles | Enforces least-privilege access across API Gateway, Lambda, S3, and MediaConvert |

---

## 📸 Implementation Screenshots

### 🖥️ Web User Interface

| Upload & Debug Interface | 
| :---: | 
| ![UI Upload](screenshots/ui/upload-screen.png) | 



### ☁️ AWS Services Configuration

| S3 Buckets & Event Trigger | API Gateway Setup |
| :---: | :---: |
| ![S3 Buckets](screenshots/aws-services/s3-buckets.png) | ![API Gateway](screenshots/aws-services/api-gateway.png) |




| Lambda: `presign1818` | Lambda: `sksumit` |
| :---: | :---: |
| ![Lambda Presign](screenshots/aws-services/lambda-presign1818.png) | ![Lambda MediaConvert](screenshots/aws-services/lambda-sksumit.png) |




| AWS Elemental MediaConvert Job |
| :---: |
| ![MediaConvert Job](screenshots/aws-services/mediaconvert-job.png) |




---

## 📂 Repository Structure
* `frontend/` — HTML/CSS/JS web app with drag-and-drop upload, progress bar, and API/CORS diagnostics.
* `backend/` — Source code for `presign1818` and `sksumit` Lambda functions.
* `screenshots/` — Screenshots of the frontend UI and AWS service configurations.

