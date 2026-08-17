# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| main    | :white_check_mark: |

## Security Considerations

### SSL/TLS Verification

This crawler uses the `requests` library which **enables SSL verification by default**. We do not disable SSL verification (`verify=False`) to prevent man-in-the-middle attacks.

### User Agent and Headers

The crawler uses a realistic User-Agent string to identify itself properly. While this may appear to "mimic" a browser, it's a standard practice for web crawlers to ensure compatibility with websites that filter requests.

### Rate Limiting

The crawler implements:
- Configurable delays between requests (default: 1 second)
- Automatic retry logic with exponential backoff for rate limiting (HTTP 429)
- Maximum retry limits to prevent infinite loops

### Input Validation

The crawler validates URLs to ensure:
- Only URLs within the `store.ui.com` domain are crawled
- Only paths starting with `/us/` are processed
- Proper URL sanitization and parsing

### File System Safety

- Filenames are sanitized to remove invalid characters
- Path traversal is prevented by sanitization
- Directory creation is controlled and validated
- File length limits are enforced (240 characters)

### Dependency Management

All dependencies are pinned to specific versions in `requirements.txt` to ensure:
- Reproducible builds
- Protection against malicious package updates
- Known vulnerability tracking

## Known Security Considerations

### 1. Web Scraping Legality

**Risk Level**: Legal/Ethical

Web scraping may violate a website's Terms of Service. Users should:
- Review the target website's `robots.txt`
- Check the Terms of Service
- Obtain permission if required
- Use the tool responsibly and ethically

### 2. Concurrent Requests

**Risk Level**: Medium

The `ThreadPoolExecutor` with multiple threads could:
- Trigger anti-bot protections
- Cause IP bans
- Overload the target server

**Mitigation**:
- Default `MAX_THREADS` is set to 10 (conservative)
- Delay between requests is enforced
- Users can reduce thread count if needed

### 3. Disk Space Consumption

**Risk Level**: Low

The crawler downloads all media files which could consume significant disk space.

**Mitigation**:
- Users should monitor available disk space
- Consider implementing size limits for downloads
- Review downloaded content periodically

### 4. Logging Sensitive Information

**Risk Level**: Low

Logs may contain URLs and error messages.

**Mitigation**:
- `crawler.log` is stored locally and not committed to git
- Review logs before sharing publicly
- Add `*.log` to `.gitignore`

## Security Best Practices for Users

### Before Running

1. **Check robots.txt**: `https://store.ui.com/robots.txt`
2. **Review Terms of Service**: Ensure compliance with website policies
3. **Test with small scope**: Verify behavior before full crawls
4. **Monitor resource usage**: Check disk space and network usage

### During Operation

1. **Monitor logs**: Watch for error patterns or rate limiting
2. **Respect 429 errors**: If rate limited, increase the `DELAY` constant
3. **Use VPN responsibly**: Don't attempt to bypass rate limits with VPN rotation
4. **Stop if blocked**: If your IP is blocked, discontinue use

### After Running

1. **Review downloaded content**: Ensure no sensitive information was captured
2. **Secure storage**: Store downloaded content securely
3. **Respect copyright**: Don't redistribute proprietary content
4. **Clean up**: Remove unnecessary downloaded files

## Reporting a Vulnerability

If you discover a security vulnerability in this project, please report it by:

1. **Do NOT** open a public GitHub issue
2. Email the repository owner directly (find email in GitHub profile or commit history)
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if available)

### What to Expect

- **Response time**: Within 48-72 hours
- **Updates**: Regular communication about the fix status
- **Credit**: Security researchers will be credited (unless they prefer anonymity)
- **Disclosure**: Coordinated disclosure after fix is released

## Security Updates

Security updates will be:
- Committed directly to the main branch
- Documented in commit messages with `[SECURITY]` prefix
- Announced in the README if critical

## Dependency Security

### Monitoring

We monitor dependencies for known vulnerabilities using:
- GitHub Dependabot alerts
- Regular manual reviews of dependency security advisories

### Updating Dependencies

To check for security updates:

```bash
pip list --outdated
pip install --upgrade -r requirements.txt
```

### Vulnerable Dependency Response

If a dependency has a known vulnerability:
1. Assess the impact on this project
2. Update to a patched version if available
3. Document any breaking changes
4. Test thoroughly before committing

## Secure Development Practices

### Code Review

All changes should be reviewed for:
- Input validation
- Output sanitization
- Error handling
- Resource limits

### Testing

Before committing changes:
1. Test with various URL patterns
2. Verify file system operations are safe
3. Check for potential injection vulnerabilities
4. Validate error handling

### Git Hygiene

- Never commit secrets, API keys, or credentials
- Use `.gitignore` for sensitive files
- Review diffs before committing
- Keep commit messages descriptive

## Additional Resources

- [OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
- [Python Security Best Practices](https://python.readthedocs.io/en/stable/library/security_warnings.html)
- [requests Security Documentation](https://requests.readthedocs.io/en/latest/user/advanced/#ssl-cert-verification)

## Changelog

### 2026-08-17
- Initial SECURITY.md creation
- Documented security considerations
- Established vulnerability reporting process
- Added dependency security guidelines
