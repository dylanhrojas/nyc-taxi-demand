terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-2"
}

data "aws_caller_identity" "me" {}

locals {
  bucket = "nyc-taxi-demand-${data.aws_caller_identity.me.account_id}"
}

# --- S3: raw/, curated/ and athena-results/ prefixes live in one bucket ---
resource "aws_s3_bucket" "data" {
  bucket        = local.bucket
  force_destroy = true # lets `terraform destroy` work even with objects inside
}

resource "aws_s3_bucket_public_access_block" "data" {
  bucket                  = aws_s3_bucket.data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "data" {
  bucket = aws_s3_bucket.data.id

  rule {
    id     = "expire-athena-results"
    status = "Enabled"
    filter {
      prefix = "athena-results/"
    }
    expiration {
      days = 7
    }
  }

  rule {
    id     = "abort-incomplete-multipart"
    status = "Enabled"
    filter {}
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

# --- Athena workgroup (created by hand earlier; import it, then apply) ---
resource "aws_athena_workgroup" "nyc_taxi" {
  name          = "nyc-taxi"
  description   = "NYC taxi project, capped scan"
  force_destroy = true

  configuration {
    enforce_workgroup_configuration    = false # CTAS need external_location
    publish_cloudwatch_metrics_enabled = true
    bytes_scanned_cutoff_per_query     = 10737418240 # 10 GB, same as the console one

    result_configuration {
      output_location = "s3://${aws_s3_bucket.data.bucket}/athena-results/"
    }
  }
}
