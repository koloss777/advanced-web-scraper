import os
import json
import gzip
from typing import Dict, Any, Optional
from datetime import datetime
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
import logging

logger = logging.getLogger(__name__)

class S3Uploader:
    """Upload scraping results to Amazon S3"""
    
    def __init__(self, 
                 bucket_name: str = None,
                 region: str = None,
                 access_key: str = None,
                 secret_key: str = None):
        
        self.bucket_name = bucket_name or os.getenv('S3_BUCKET_NAME')
        self.region = region or os.getenv('S3_REGION', 'us-east-1')
        
        # Initialize S3 client
        self.s3_client = boto3.client(
            's3',
            region_name=self.region,
            aws_access_key_id=access_key or os.getenv('S3_ACCESS_KEY'),
            aws_secret_access_key=secret_key or os.getenv('S3_SECRET_KEY')
        )
        
        # Verify credentials and bucket access
        self._verify_setup()
    
    def _verify_setup(self) -> None:
        """Verify S3 credentials and bucket access"""
        try:
            # Test credentials
            self.s3_client.list_buckets()
            
            # Check if bucket exists
            if self.bucket_name:
                self.s3_client.head_bucket(Bucket=self.bucket_name)
                logger.info(f"S3 setup verified for bucket: {self.bucket_name}")
            
        except NoCredentialsError:
            logger.error("S3 credentials not found")
            raise
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                logger.error(f"S3 bucket {self.bucket_name} not found")
            else:
                logger.error(f"S3 setup error: {e}")
            raise
    
    def upload_scrape_result(self, 
                            result_data: Dict[str, Any],
                            url: str,
                            folder: str = "scraping-results",
                            compress: bool = True) -> str:
        """Upload single scraping result to S3"""
        
        try:
            # Generate S3 key
            timestamp = datetime.utcnow().strftime("%Y/%m/%d/%H")
            filename = self._generate_filename(url)
            s3_key = f"{folder}/{timestamp}/{filename}"
            
            # Prepare data
            upload_data = {
                'url': url,
                'scraped_at': datetime.utcnow().isoformat(),
                'data': result_data
            }
            
            # Convert to JSON
            json_data = json.dumps(upload_data, ensure_ascii=False, indent=2)
            
            # Compress if requested
            if compress:
                json_data = gzip.compress(json_data.encode('utf-8'))
                s3_key += '.gz'
                content_type = 'application/gzip'
                content_encoding = 'gzip'
            else:
                json_data = json_data.encode('utf-8')
                content_type = 'application/json'
                content_encoding = None
            
            # Upload to S3
            upload_args = {
                'Bucket': self.bucket_name,
                'Key': s3_key,
                'Body': json_data,
                'ContentType': content_type,
                'Metadata': {
                    'source-url': url,
                    'upload-timestamp': datetime.utcnow().isoformat()
                }
            }
            
            if content_encoding:
                upload_args['ContentEncoding'] = content_encoding
            
            self.s3_client.put_object(**upload_args)
            
            s3_url = f"s3://{self.bucket_name}/{s3_key}"
            logger.info(f"Uploaded scrape result to {s3_url}")
            
            return s3_url
            
        except Exception as e:
            logger.error(f"Failed to upload scrape result to S3: {e}")
            raise
    
    def upload_batch_results(self, 
                            results: list,
                            batch_id: str,
                            folder: str = "batch-results",
                            compress: bool = True) -> str:
        """Upload batch scraping results to S3"""
        
        try:
            # Generate S3 key
            timestamp = datetime.utcnow().strftime("%Y/%m/%d/%H")
            filename = f"batch_{batch_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
            s3_key = f"{folder}/{timestamp}/{filename}"
            
            # Prepare data
            upload_data = {
                'batch_id': batch_id,
                'scraped_at': datetime.utcnow().isoformat(),
                'total_results': len(results),
                'results': results
            }
            
            # Convert to JSON
            json_data = json.dumps(upload_data, ensure_ascii=False, indent=2)
            
            # Compress if requested
            if compress:
                json_data = gzip.compress(json_data.encode('utf-8'))
                s3_key += '.gz'
                content_type = 'application/gzip'
                content_encoding = 'gzip'
            else:
                json_data = json_data.encode('utf-8')
                content_type = 'application/json'
                content_encoding = None
            
            # Upload to S3
            upload_args = {
                'Bucket': self.bucket_name,
                'Key': s3_key,
                'Body': json_data,
                'ContentType': content_type,
                'Metadata': {
                    'batch-id': batch_id,
                    'total-results': str(len(results)),
                    'upload-timestamp': datetime.utcnow().isoformat()
                }
            }
            
            if content_encoding:
                upload_args['ContentEncoding'] = content_encoding
            
            self.s3_client.put_object(**upload_args)
            
            s3_url = f"s3://{self.bucket_name}/{s3_key}"
            logger.info(f"Uploaded batch results to {s3_url}")
            
            return s3_url
            
        except Exception as e:
            logger.error(f"Failed to upload batch results to S3: {e}")
            raise
    
    def upload_screenshot(self, 
                         screenshot_data: bytes,
                         url: str,
                         folder: str = "screenshots") -> str:
        """Upload screenshot to S3"""
        
        try:
            # Generate S3 key
            timestamp = datetime.utcnow().strftime("%Y/%m/%d")
            filename = self._generate_filename(url) + '.png'
            s3_key = f"{folder}/{timestamp}/{filename}"
            
            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=screenshot_data,
                ContentType='image/png',
                Metadata={
                    'source-url': url,
                    'capture-timestamp': datetime.utcnow().isoformat()
                }
            )
            
            s3_url = f"s3://{self.bucket_name}/{s3_key}"
            logger.info(f"Uploaded screenshot to {s3_url}")
            
            return s3_url
            
        except Exception as e:
            logger.error(f"Failed to upload screenshot to S3: {e}")
            raise
    
    def download_result(self, s3_key: str) -> Dict[str, Any]:
        """Download and parse result from S3"""
        
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            data = response['Body'].read()
            
            # Check if compressed
            if s3_key.endswith('.gz'):
                data = gzip.decompress(data)
            
            # Parse JSON
            result = json.loads(data.decode('utf-8'))
            
            logger.info(f"Downloaded result from s3://{self.bucket_name}/{s3_key}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to download result from S3: {e}")
            raise
    
    def list_results(self, 
                    folder: str = "scraping-results",
                    date_prefix: str = None,
                    max_keys: int = 1000) -> list:
        """List results in S3 bucket"""
        
        try:
            list_args = {
                'Bucket': self.bucket_name,
                'Prefix': f"{folder}/{date_prefix}" if date_prefix else folder,
                'MaxKeys': max_keys
            }
            
            response = self.s3_client.list_objects_v2(**list_args)
            
            results = []
            for obj in response.get('Contents', []):
                results.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'].isoformat(),
                    's3_url': f"s3://{self.bucket_name}/{obj['Key']}"
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to list S3 results: {e}")
            raise
    
    def delete_old_results(self, days_old: int = 30) -> int:
        """Delete results older than specified days"""
        
        try:
            from datetime import timedelta
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            # List all objects
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name
            )
            
            deleted_count = 0
            for obj in response.get('Contents', []):
                if obj['LastModified'].replace(tzinfo=None) < cutoff_date:
                    self.s3_client.delete_object(
                        Bucket=self.bucket_name,
                        Key=obj['Key']
                    )
                    deleted_count += 1
            
            logger.info(f"Deleted {deleted_count} old results from S3")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to delete old results from S3: {e}")
            raise
    
    def _generate_filename(self, url: str) -> str:
        """Generate safe filename from URL"""
        import hashlib
        import re
        
        # Extract domain
        domain = re.sub(r'https?://', '', url).split('/')[0]
        
        # Create hash of full URL
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        
        # Generate timestamp
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        
        # Combine into filename
        filename = f"{domain}_{timestamp}_{url_hash}.json"
        
        # Remove invalid characters
        filename = re.sub(r'[^a-zA-Z0-9._-]', '_', filename)
        
        return filename