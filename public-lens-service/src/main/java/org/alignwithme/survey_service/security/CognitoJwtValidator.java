package org.alignwithme.survey_service.security;

import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.jwk.source.JWKSource;
import com.nimbusds.jose.jwk.source.RemoteJWKSet;
import com.nimbusds.jose.proc.JWSKeySelector;
import com.nimbusds.jose.proc.JWSVerificationKeySelector;
import com.nimbusds.jose.proc.SecurityContext;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.proc.ConfigurableJWTProcessor;
import com.nimbusds.jwt.proc.DefaultJWTProcessor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

import java.net.URL;
import java.util.Date;
import java.util.List;

/**
 * Validates Cognito User Pool JWTs (id_token or access_token) using the pool JWKS.
 * JWKS loading is lazy so the rest of the API can start without contacting Cognito.
 */
@Component
public class CognitoJwtValidator {

    @Value("${cognito.region}")
    private String region;

    @Value("${cognito.userPoolId}")
    private String userPoolId;

    @Value("${cognito.clientId}")
    private String clientId;

    private volatile String issuer;
    private volatile ConfigurableJWTProcessor<SecurityContext> jwtProcessor;

    private void ensureInitialized() {
        if (jwtProcessor != null) {
            return;
        }
        synchronized (this) {
            if (jwtProcessor != null) {
                return;
            }
            try {
                String resolvedIssuer = String.format(
                        "https://cognito-idp.%s.amazonaws.com/%s",
                        region,
                        userPoolId
                );
                URL jwksUrl = new URL(resolvedIssuer + "/.well-known/jwks.json");
                JWKSource<SecurityContext> keySource = new RemoteJWKSet<>(jwksUrl);
                ConfigurableJWTProcessor<SecurityContext> processor = new DefaultJWTProcessor<>();
                JWSKeySelector<SecurityContext> keySelector =
                        new JWSVerificationKeySelector<>(JWSAlgorithm.RS256, keySource);
                processor.setJWSKeySelector(keySelector);
                this.issuer = resolvedIssuer;
                this.jwtProcessor = processor;
            } catch (Exception ex) {
                throw new ResponseStatusException(
                        HttpStatus.SERVICE_UNAVAILABLE,
                        "Unable to initialize Cognito JWT validation",
                        ex
                );
            }
        }
    }

    public CognitoAuthenticatedUser validateBearerToken(String authorizationHeader) {
        if (authorizationHeader == null || authorizationHeader.isBlank()) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Missing Authorization header");
        }
        String raw = authorizationHeader.trim();
        if (!raw.regionMatches(true, 0, "Bearer ", 0, 7)) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Expected Bearer token");
        }
        String token = raw.substring(7).trim();
        if (token.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Empty Bearer token");
        }

        ensureInitialized();

        try {
            JWTClaimsSet claims = jwtProcessor.process(token, null);
            validateClaims(claims);
            String sub = claims.getSubject();
            if (sub == null || sub.isBlank()) {
                throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Token missing sub");
            }
            String email = claims.getStringClaim("email");
            String username = claims.getStringClaim("username");
            if (username == null || username.isBlank()) {
                username = claims.getStringClaim("cognito:username");
            }
            return new CognitoAuthenticatedUser(
                    sub,
                    CognitoAuthenticatedUser.buildKeys(sub, email, username)
            );
        } catch (ResponseStatusException ex) {
            throw ex;
        } catch (Exception ex) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid Cognito token", ex);
        }
    }

    private void validateClaims(JWTClaimsSet claims) throws java.text.ParseException {
        Date exp = claims.getExpirationTime();
        if (exp == null || exp.before(new Date())) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Token expired");
        }
        String iss = claims.getIssuer();
        if (iss == null || !iss.equals(issuer)) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid token issuer");
        }
        String tokenUse = claims.getStringClaim("token_use");
        if (tokenUse == null || !(tokenUse.equals("id") || tokenUse.equals("access"))) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Unsupported token_use");
        }
        if ("id".equals(tokenUse)) {
            Object aud = claims.getClaim("aud");
            if (!audienceContainsClient(aud)) {
                throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid token audience");
            }
        } else {
            String tokenClientId = claims.getStringClaim("client_id");
            if (tokenClientId == null || !tokenClientId.equals(clientId)) {
                throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid token client_id");
            }
        }
    }

    private boolean audienceContainsClient(Object aud) {
        if (aud == null) {
            return false;
        }
        if (aud instanceof String) {
            return clientId.equals(aud);
        }
        if (aud instanceof List) {
            for (Object item : (List<?>) aud) {
                if (clientId.equals(String.valueOf(item))) {
                    return true;
                }
            }
        }
        return false;
    }
}
