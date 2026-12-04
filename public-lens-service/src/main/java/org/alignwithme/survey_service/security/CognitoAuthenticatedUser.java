package org.alignwithme.survey_service.security;

import java.util.LinkedHashSet;
import java.util.Set;

/**
 * Identity extracted from a validated Cognito JWT.
 * Matching keys are used only against UserResponse.userId — never trusted from the client body.
 */
public class CognitoAuthenticatedUser {

    private final String sub;
    private final Set<String> identityKeys;

    public CognitoAuthenticatedUser(String sub, Set<String> identityKeys) {
        this.sub = sub;
        this.identityKeys = identityKeys;
    }

    public String getSub() {
        return sub;
    }

    public Set<String> getIdentityKeys() {
        return identityKeys;
    }

    public static Set<String> buildKeys(String sub, String email, String username) {
        Set<String> keys = new LinkedHashSet<>();
        if (sub != null && !sub.isBlank()) {
            keys.add(sub.trim());
        }
        if (email != null && !email.isBlank()) {
            keys.add(email.trim());
        }
        if (username != null && !username.isBlank()) {
            keys.add(username.trim());
        }
        return keys;
    }
}
