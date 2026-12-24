import os
import json
import logging
import boto3
import urllib.parse
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# --- Environment Variables (Read from Lambda Configuration) ---
DEFAULT_REGION = os.environ.get("AWS_REGION", "us-east-1")
DEFAULT_ROLE = os.environ.get("JOB_ROLE_ARN", "ADD your Role ARN")

def build_job_settings(input_file: str, output_bucket: str):
    """
    Build MediaConvert job settings for HLS, MP4, and Thumbnails.
    FIXED: Added ContainerSettings (RAW) to the Thumbnail output.
    """
    if not output_bucket.endswith("/"):
        output_bucket = output_bucket + "/"

    job_settings = {
        "Inputs": [
            {
                "FileInput": input_file,
                "AudioSelectors": {
                    "Audio Selector 1": {
                        "DefaultSelection": "DEFAULT"
                    }
                },
                "VideoSelector": {}
            }
        ],

        "OutputGroups": [
            # ======================================
            # HLS OUTPUT GROUP
            # ======================================
            {
                "Name": "HLS Group",
                "OutputGroupSettings": {
                    "Type": "HLS_GROUP_SETTINGS",
                    "HlsGroupSettings": {
                        "Destination": output_bucket + "hls/",
                        "SegmentLength": 10, 
                        "ManifestDurationFormat": "INTEGER",
                        "MinSegmentLength": 0
                    }
                },
                "Outputs": [
                    # ---------- 360p Output (Outputs[0]) ----------
                    {
                        "NameModifier": "_360p", 
                        "VideoDescription": {
                            "Width": 640, "Height": 360,
                            "CodecSettings": {
                                "Codec": "H_264",
                                "H264Settings": {
                                    "RateControlMode": "QVBR",
                                    "MaxBitrate": 1600000,
                                    "SceneChangeDetect": "TRANSITION_DETECTION",
                                    "QvbrSettings": {
                                        "QvbrQualityLevel": 8
                                    }
                                }
                            }
                        },
                        "AudioDescriptions": [
                            {
                                "CodecSettings": {
                                    "Codec": "AAC",
                                    "AacSettings": {
                                        "Bitrate": 96000,
                                        "SampleRate": 48000,
                                        "CodingMode": "CODING_MODE_2_0"
                                    }
                                }
                            }
                        ],
                        "ContainerSettings": {"Container": "M3U8"}
                    },

                    # ---------- 540p Output (Outputs[1]) ----------
                    {
                        "NameModifier": "_540p", 
                        "VideoDescription": {
                            "Width": 960, "Height": 540,
                            "CodecSettings": {
                                "Codec": "H_264",
                                "H264Settings": {
                                    "RateControlMode": "QVBR",
                                    "MaxBitrate": 2500000,
                                    "QvbrSettings": {
                                        "QvbrQualityLevel": 8
                                    }
                                }
                            }
                        },
                        "AudioDescriptions": [
                            {
                                "CodecSettings": {
                                    "Codec": "AAC",
                                    "AacSettings": {
                                        "Bitrate": 128000,
                                        "SampleRate": 48000,
                                        "CodingMode": "CODING_MODE_2_0"
                                    }
                                }
                            }
                        ],
                        "ContainerSettings": {"Container": "M3U8"}
                    },

                    # ---------- 720p Output (Outputs[2]) ----------
                    {
                        "NameModifier": "_720p", 
                        "VideoDescription": {
                            "Width": 1280, "Height": 720,
                            "CodecSettings": {
                                "Codec": "H_264",
                                "H264Settings": {
                                    "RateControlMode": "QVBR",
                                    "MaxBitrate": 4000000,
                                    "QvbrSettings": {
                                        "QvbrQualityLevel": 8
                                    }
                                }
                            }
                        },
                        "AudioDescriptions": [
                            {
                                "CodecSettings": {
                                    "Codec": "AAC",
                                    "AacSettings": {
                                        "Bitrate": 160000,
                                        "SampleRate": 48000,
                                        "CodingMode": "CODING_MODE_2_0"
                                    }
                                }
                            }
                        ],
                        "ContainerSettings": {"Container": "M3U8"}
                    }
                ]
            },

            # ======================================
            # MP4 OUTPUT GROUP
            # ======================================
            {
                "Name": "MP4 Group",
                "OutputGroupSettings": {
                    "Type": "FILE_GROUP_SETTINGS",
                    "FileGroupSettings": {
                        "Destination": output_bucket + "mp4/"
                    }
                },
                "Outputs": [
                    {
                        "ContainerSettings": {"Container": "MP4"},
                        "VideoDescription": {
                            "Width": 1280, "Height": 720,
                            "CodecSettings": {
                                "Codec": "H_264",
                                "H264Settings": {
                                    "RateControlMode": "QVBR",
                                    "MaxBitrate": 4000000,
                                    "QvbrSettings": {
                                        "QvbrQualityLevel": 9
                                    }
                                }
                            }
                        },
                        "AudioDescriptions": [
                            {
                                "CodecSettings": {
                                    "Codec": "AAC",
                                    "AacSettings": {
                                        "Bitrate": 192000,
                                        "SampleRate": 48000,
                                        "CodingMode": "CODING_MODE_2_0"
                                    }
                                }
                            }
                        ]
                    }
                ]
            },

            # ======================================
            # THUMBNAIL OUTPUT
            # ======================================
            {
                "Name": "Thumbnails",
                "OutputGroupSettings": {
                    "Type": "FILE_GROUP_SETTINGS",
                    "FileGroupSettings": {
                        "Destination": output_bucket + "thumbs/"
                    }
                },
                "Outputs": [
                    {
                        "ContainerSettings": { # <--- FINAL FIX APPLIED
                            "Container": "RAW"
                        },
                        "VideoDescription": {
                            "CodecSettings": {
                                "Codec": "FRAME_CAPTURE",
                                "FrameCaptureSettings": {
                                    "FramerateNumerator": 1,
                                    "FramerateDenominator": 1,
                                    "MaxCaptures": 30,
                                    "Quality": 100
                                }
                            },
                            "Width": 7680, "Height": 4320
                        }
                    }
                ]
            }
        ]
    }
    return job_settings

def lambda_handler(event, context):
    """
    Main handler function.
    """
    endpoint = os.environ.get("MEDIACONVERT_ENDPOINT")
    output_bucket = os.environ.get("OUTPUT_BUCKET")
    job_role = os.environ.get("JOB_ROLE_ARN", DEFAULT_ROLE)

    if not endpoint or not output_bucket:
        logger.error("Missing required environment variables.")
        return {"status": "error", "message": "Missing MEDIACONVERT_ENDPOINT or OUTPUT_BUCKET"}

    try:
        mc = boto3.client("mediaconvert", region_name=DEFAULT_REGION, endpoint_url=endpoint)
    except Exception as e:
        logger.exception("Failed to create MediaConvert client")
        return {"status": "error", "message": str(e)}

    # Determine input file from S3 event (FIXED LOGIC)
    input_file = None
    key = None 

    try:
        s3_record = event.get("Records", [{}])[0].get("s3", {})
        bucket = s3_record.get("bucket", {}).get("name")
        key_encoded = s3_record.get("object", {}).get("key") 

        if bucket and key_encoded:
            # Decode the S3 key
            key = urllib.parse.unquote_plus(key_encoded)
            input_file = f"s3://{bucket}/{key}"
        elif "input_s3" in event:
            # Allows for manual testing
            input_file = event["input_s3"]
            key = input_file.split("/")[-1] 
        else:
            raise ValueError("Invalid S3 event structure: missing Records, bucket, or key.")
            
    except Exception as e:
        logger.exception("Failed to determine input file from S3 event.")
        return {"status": "error", "message": f"Input error: {str(e)}"}

    logger.info("Creating MediaConvert job for input: %s", input_file)

    settings = build_job_settings(input_file, output_bucket)

    try:
        response = mc.create_job(Role=job_role, Settings=settings)
        job_id = response["Job"]["Id"]
        
        # Return data needed for tracking
        return {
            "status": "job_created", 
            "jobId": job_id, 
            "input_key": key,
            "output_bucket": output_bucket
        }
        
    except ClientError as e:
        code = e.response.get("Error", {}).get("Code")
        msg = e.response.get("Error", {}).get("Message")
        logger.error("ClientError creating job: %s - %s", code, msg)
        # Re-raise the error detail for API gateway/debugging
        return {"status": "error", "code": code, "message": msg}
        
    except Exception as e:
        logger.exception("Unexpected error creating job")
        return {"status": "error", "message": str(e)}
