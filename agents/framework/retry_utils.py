"""
Retry utilities for agent framework

Provides reusable retry mechanisms with exponential backoff and AWS waiter wrappers
to replace arbitrary time.sleep() calls in production code.
"""

import time
import logging
from typing import Callable, Any, Optional
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    RetryError
)
import boto3
from botocore.exceptions import ClientError, WaiterError

logger = logging.getLogger(__name__)


class RetryHandler:
    """Configurable retry mechanism with exponential backoff"""
    
    @staticmethod
    def retry_with_backoff(
        func: Callable,
        max_attempts: int = 3,
        min_wait: int = 1,
        max_wait: int = 10,
        multiplier: int = 2,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute function with exponential backoff retry
        
        Args:
            func: Function to execute
            max_attempts: Maximum number of retry attempts
            min_wait: Minimum wait time in seconds
            max_wait: Maximum wait time in seconds
            multiplier: Exponential backoff multiplier
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func
            
        Returns:
            Result from func
            
        Raises:
            RetryError: If all retry attempts fail
        """
        @retry(
            stop=stop_after_attempt(max_attempts),
            wait=wait_exponential(multiplier=multiplier, min=min_wait, max=max_wait),
            reraise=True
        )
        def _execute():
            return func(*args, **kwargs)
        
        try:
            return _execute()
        except RetryError as e:
            logger.error(f"All retry attempts failed for {func.__name__}: {e}")
            raise
    
    @staticmethod
    def wait_for_resource(
        check_func: Callable[[], bool],
        timeout: int = 60,
        interval: int = 5,
        resource_name: str = "resource"
    ) -> bool:
        """
        Poll for resource availability with timeout
        
        Args:
            check_func: Function that returns True when resource is ready
            timeout: Maximum time to wait in seconds
            interval: Polling interval in seconds
            resource_name: Name of resource for logging
            
        Returns:
            bool: True if resource became available, False if timeout
        """
        start_time = time.time()
        elapsed = 0
        
        while elapsed < timeout:
            try:
                if check_func():
                    logger.info(f"{resource_name} is ready after {elapsed:.1f}s")
                    return True
            except Exception as e:
                logger.debug(f"Check failed for {resource_name}: {e}")
            
            time.sleep(interval)  # nosemgrep: arbitrary-sleep
            elapsed = time.time() - start_time
        
        logger.warning(f"{resource_name} not ready after {timeout}s timeout")
        return False


class AWSWaiterHelper:
    """Helper class for AWS resource waiters"""
    
    @staticmethod
    def wait_for_iam_role(role_name: str, timeout: int = 60) -> bool:
        """
        Wait for IAM role to be available and propagated
        
        Args:
            role_name: Name of the IAM role
            timeout: Maximum time to wait in seconds
            
        Returns:
            bool: True if role is available
        """
        iam_client = boto3.client('iam')
        
        def check_role():
            try:
                iam_client.get_role(RoleName=role_name)
                return True
            except ClientError as e:
                if e.response['Error']['Code'] == 'NoSuchEntity':
                    return False
                raise
        
        logger.info(f"Waiting for IAM role {role_name} to propagate...")
        return RetryHandler.wait_for_resource(
            check_func=check_role,
            timeout=timeout,
            interval=2,
            resource_name=f"IAM role {role_name}"
        )
    
    @staticmethod
    def wait_for_lambda_function(function_name: str, timeout: int = 300) -> bool:
        """
        Wait for Lambda function to be active
        
        Args:
            function_name: Name of the Lambda function
            timeout: Maximum time to wait in seconds
            
        Returns:
            bool: True if function is active
        """
        lambda_client = boto3.client('lambda')
        
        try:
            waiter = lambda_client.get_waiter('function_active_v2')
            waiter.wait(
                FunctionName=function_name,
                WaiterConfig={
                    'Delay': 5,
                    'MaxAttempts': timeout // 5
                }
            )
            logger.info(f"Lambda function {function_name} is active")
            return True
        except WaiterError as e:
            logger.error(f"Lambda function {function_name} failed to become active: {e}")
            return False
    
    @staticmethod
    def wait_for_stack_complete(stack_name: str, timeout: int = 600) -> bool:
        """
        Wait for CloudFormation stack to complete
        
        Args:
            stack_name: Name of the CloudFormation stack
            timeout: Maximum time to wait in seconds
            
        Returns:
            bool: True if stack completed successfully
        """
        cfn_client = boto3.client('cloudformation')
        
        try:
            waiter = cfn_client.get_waiter('stack_create_complete')
            waiter.wait(
                StackName=stack_name,
                WaiterConfig={
                    'Delay': 10,
                    'MaxAttempts': timeout // 10
                }
            )
            logger.info(f"CloudFormation stack {stack_name} completed")
            return True
        except WaiterError as e:
            logger.error(f"CloudFormation stack {stack_name} failed: {e}")
            return False
    
    @staticmethod
    def wait_for_agentcore_endpoint(
        runtime,
        timeout: int = 300,
        interval: int = 10
    ) -> Optional[str]:
        """
        Wait for AgentCore endpoint to be ready
        
        Args:
            runtime: AgentCore Runtime instance
            timeout: Maximum time to wait in seconds
            interval: Polling interval in seconds
            
        Returns:
            str: Final status or None if error
        """
        end_statuses = ['READY', 'CREATE_FAILED', 'DELETE_FAILED', 'UPDATE_FAILED']
        start_time = time.time()
        
        logger.info("Waiting for AgentCore endpoint to be ready...")
        
        while (time.time() - start_time) < timeout:
            try:
                status_response = runtime.status()
                status = status_response.endpoint['status']
                
                logger.info(f"AgentCore endpoint status: {status}")
                
                if status in end_statuses:
                    return status
                
                time.sleep(interval) # nosemgrep: arbitrary-sleep
                
            except Exception as e:
                logger.error(f"Error checking AgentCore status: {e}")
                return None
        
        logger.warning(f"AgentCore endpoint not ready after {timeout}s timeout")
        return None



class RateLimiter:
    """Simple rate limiter for API calls"""
    
    def __init__(self, calls_per_second: float):
        """
        Initialize rate limiter
        
        Args:
            calls_per_second: Maximum number of calls allowed per second
        """
        self.calls_per_second = calls_per_second
        self.min_interval = 1.0 / calls_per_second
        self.last_call_time = 0.0
    
    def wait(self):
        """Wait if necessary to respect rate limit"""
        current_time = time.time()
        time_since_last_call = current_time - self.last_call_time
        
        if time_since_last_call < self.min_interval:
            sleep_time = self.min_interval - time_since_last_call
            time.sleep(sleep_time)  # nosemgrep: arbitrary-sleep
        
        self.last_call_time = time.time()
